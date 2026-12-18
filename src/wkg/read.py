from .core import Error, check, db, ident, mac, one, seal, unseal
from .native import catalog


def meta(api, doc, bases):
    m = api.get_knowledge(ident(doc))["data"]
    check(
        isinstance(m, dict) and m.get("id") == doc and m.get("knowledge_base_id") in bases,
        "ACCESS_DENIED",
    )
    return m


def filtered(bases, ids):
    if ids is None:
        return sorted(bases)
    check(all(ident(i) in bases for i in ids), "ACCESS_DENIED")
    return sorted(set(ids))


def search(api, bases, args):
    selected = filtered(bases, args.get("knowledge_base_ids"))
    if not selected:
        return dict(code="NO_AVAILABLE_KB", hits=[])
    count = args.get("match_count", 5)
    check(len(selected) <= 200, "SCOPE_LIMIT")
    resp = api.search(args["query"].strip(), selected, count)
    rows = resp["data"]
    check(
        isinstance(rows, list) and (resp.get("meta") or {}).get("partial") is not True,
        "SCOPE_INCOMPLETE",
    )
    hits = []
    for row in rows[:count]:
        doc = ident(row.get("knowledge_id"))
        kb = row.get("knowledge_base_id") or meta(api, doc, bases)["knowledge_base_id"]
        check(kb in selected, "ACCESS_DENIED")
        check(isinstance(row.get("content"), str), "UPSTREAM_INVALID")
        hit = dict(
            knowledge_id=doc,
            knowledge_base_id=kb,
            source=bases[kb]["source"],
            text=row["content"],
            title=row.get("knowledge_title") or "",
        )
        if row.get("id"):
            hit["chunk_id"] = ident(row["id"])
        for k in ("chunk_index", "start_at", "end_at"):
            if type(row.get(k)) is int:
                hit[k] = row[k]
        hits.append(hit)
    return dict(code="OK" if hits else "NO_MATCH", hits=hits)


def page_data(response, page, size):
    rows = response["data"]
    info = response.get("meta") or response
    if "total" not in info:
        info = response
    total = info.get("total")
    check(
        isinstance(rows, list)
        and len(rows) <= size
        and type(total) is int
        and total >= 0
        and info.get("page", page) == page
        and info.get("page_size", size) == size,
        "UPSTREAM_INVALID",
    )
    more = page * size < total
    check(rows or not more, "SCOPE_INCOMPLETE")
    return rows, more


def cursor(p, name, args, bases):
    criteria = {k: v for k, v in args.items() if k not in ("page", "cursor")}
    marker = mac(
        "page", [p["stamp"], name, criteria, sorted((i, b["source"]) for i, b in bases.items())]
    )
    old = {}
    if args.get("cursor"):
        old = unseal(args["cursor"])
        check(old.pop("marker") == marker, "CURSOR_INVALID")

    def wrap(state):
        return seal({"marker": marker, **state}) if state else None

    return old, wrap


def listing(api, p, bases, args):
    ids = filtered(bases, [args["knowledge_base_id"]] if "knowledge_base_id" in args else None)
    if not ids:
        return dict(code="NO_AVAILABLE_KB", pages=[], next_cursor=None)
    check(len(ids) <= 200, "SCOPE_LIMIT")
    positions, wrap = cursor(p, "list", args, bases)
    if not positions:
        positions = {i: [args.get("page", 1), None] for i in ids}
    size = args.get("page_size", 20)
    out = []
    future = {}
    complete = True
    for i, (page, boundary) in positions.items():
        try:
            if boundary:
                last = api.list_knowledge(i, page - 1, size)
                check(mac("boundary", last["data"]) == boundary, "CURSOR_INVALID")
            rows, more = page_data(api.list_knowledge(i, page, size), page, size)
            docs = []
            for row in rows:
                check(row.get("knowledge_base_id", i) == i, "ACCESS_DENIED")
                docs.append(
                    dict(
                        knowledge_id=ident(row.get("id")),
                        title=row.get("title", ""),
                        parse_status=row.get("parse_status", "unknown"),
                    )
                )
            if more:
                future[i] = [page + 1, mac("boundary", rows)]
            out.append(
                dict(
                    knowledge_base_id=i,
                    source=bases[i]["source"],
                    page=page,
                    documents=docs,
                    has_more=more,
                    code="OK",
                )
            )
        except Error as e:
            if e.code in ("ACCESS_DENIED", "CURSOR_INVALID", "UPSTREAM_DENIED", "CANCELLED"):
                raise
            out.append(dict(knowledge_base_id=i, code=e.code, documents=[], has_more=None))
            future[i] = [page, boundary]
            complete = False
    return dict(
        pages=out,
        code="OK" if complete else "SCOPE_INCOMPLETE",
        complete=complete,
        next_cursor=wrap(future),
    )


def read_doc(api, p, bases, args, status):
    doc = args["knowledge_id"]
    m = meta(api, doc, bases)
    kb = m["knowledge_base_id"]
    out = dict(
        knowledge_id=doc, knowledge_base_id=kb, title=m.get("title", ""), source=bases[kb]["source"]
    )
    state = m.get("parse_status")
    if status:
        with db() as c:
            verified = one(
                c,
                "SELECT 1 FROM receipts WHERE domain=%s AND target=%s AND doc=%s AND verified",
                p["domain"],
                kb,
                doc,
            )
        label = {
            "pending": "PROCESSING",
            "processing": "PROCESSING",
            "finalizing": "PROCESSING",
            "completed": "PARSED",
            "failed": "FAILED",
            "cancelled": "FAILED",
            "deleting": "DELETING",
        }.get(state, "UNRECOGNIZED")
        return dict(
            **out,
            parse_status=label,
            native_status=state if label != "UNRECOGNIZED" else None,
            retrieval_verified=bool(verified and label == "PARSED"),
            reason="UPSTREAM_PARSE_FAILED" if label == "FAILED" else None,
        )
    check(state == "completed", "DOCUMENT_NOT_READY")
    previous, wrap = cursor(p, "read", args, bases)
    size = args.get("page_size", 20)
    page = previous.get("page", args.get("page", 1))
    revision = mac("rev", [kb, m.get("updated_at"), m.get("version")])
    if previous:
        check(revision == previous["revision"], "CURSOR_INVALID")
        if previous["boundary_page"] != page:
            prior = api.list_chunks(doc, page - 1, size)
            check(mac("chunks", prior["data"]) == previous["boundary"], "CURSOR_INVALID")
    rows, more = page_data(api.list_chunks(doc, page, size), page, size)
    sig = mac("chunks", rows)
    if previous and previous["boundary_page"] == page:
        check(previous["boundary"] == sig, "CURSOR_INVALID")
    rows.sort(key=lambda row: (row["chunk_index"], row["id"]))
    chunks = []
    remaining = 262144
    pos = previous.get("index", 0)
    offset = previous.get("offset", 0)
    future = None
    for idx in range(pos, len(rows)):
        row = rows[idx]
        check(
            row.get("knowledge_id") == doc and row.get("knowledge_base_id", kb) == kb, "ACCESS_DENIED"
        )
        value = row["content"][offset:]
        part = value.encode()[:remaining].decode("utf8", errors="ignore")
        if part:
            chunks.append(
                dict(
                    chunk_id=ident(row["id"]),
                    chunk_index=row["chunk_index"],
                    offset=offset,
                    text=part,
                )
            )
            remaining -= len(part.encode())
        if len(part) < len(value):
            future = dict(page=page, index=idx, offset=offset + len(part))
            break
        offset = 0
    check(chunks, "DOCUMENT_NOT_READY")
    if more and not future:
        future = dict(page=page + 1)
    if future:
        future.update(boundary=sig, boundary_page=page, revision=revision)
    return dict(**out, chunks=chunks, truncated=bool(future), next_cursor=wrap(future))


def read(api, p, name, args):
    scope = args.get("scope", "all")
    bases, complete = catalog(p, api, scope, partial=name == "list_knowledge_bases")
    if name == "list_knowledge_bases":
        return dict(
            scope=scope,
            bases=[bases[k] for k in sorted(bases)],
            complete=complete,
            code="SCOPE_INCOMPLETE" if not complete else ("OK" if bases else "NO_AVAILABLE_KB"),
        )
    if name == "search_knowledge":
        out = dict(scope=scope, **search(api, bases, args))
    elif name == "list_documents":
        out = dict(scope=scope, **listing(api, p, bases, args))
    else:
        out = read_doc(api, p, bases, args, name == "get_document_status")
    # Check scope again before releasing upstream content, including old references.
    fresh, _ = catalog(p, api, scope)
    check(
        all(i in fresh and fresh[i]["source"] == kb["source"] for i, kb in bases.items()),
        "ACCESS_DENIED",
    )
    return out
