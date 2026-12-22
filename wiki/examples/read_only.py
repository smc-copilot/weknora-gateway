"""WeKnora 0.9.1 REST read-only sample, Python 3.9+. Only for a trusted service host.
Pass the authorized KB set from a trusted policy, never from unchecked end-user input.
This CLI is an operator sample, not a Gateway or a policy enforcement service.
"""
import argparse
import json
import os
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
from urllib.error import HTTPError, URLError


class RefuseRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def ident(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,160}', value):
        raise ValueError('Invalid or missing identifier')
    return value


def client(base, token):
    u = urlsplit(base)
    if u.scheme not in ('https', 'http') or not u.hostname or u.username is not None or u.query or u.fragment:
        raise ValueError('Expected a trusted WeKnora API root ending in /api/v1')
    if not u.path.rstrip('/').endswith('/api/v1') or not token.strip():
        raise ValueError('Provide WEKNORA_API_ROOT ending in /api/v1 and WEKNORA_SPACE_KEY')
    if u.scheme == 'http' and u.hostname not in ('127.0.0.1', 'localhost', '::1'):
        raise ValueError('Use HTTPS or a loopback endpoint for this sample')
    opener = build_opener(RefuseRedirect)

    def call(path, body=None):
        if body is not None and path != '/knowledge-search':
            raise ValueError('Only a knowledge-search POST is supported')
        data = json.dumps(body).encode() if body is not None else None
        headers = {'X-API-Key': token, 'Accept': 'application/json'}
        if body is not None:
            headers['Content-Type'] = 'application/json'
        req = Request(base.rstrip('/') + path, data=data, headers=headers)
        with opener.open(req, timeout=45) as response:
            payload = json.load(response)
        if not isinstance(payload, dict) or payload.get('success') is not True or 'data' not in payload:
            raise ValueError('Unexpected response at ' + path.split('?')[0])
        return payload
    return call


def rows(payload):
    value = payload['data']
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError('Expected a JSON array')
    return value


def discover(call, org=None):
    own = {ident(k['id']) for k in rows(call('/knowledge-bases'))}
    shared = {ident(k['knowledge_base']['id']) for k in rows(call('/shared-knowledge-bases'))
              if not k.get('source_from_agent') and k.get('share_id')}
    if org:
        # Keep personal KBs, narrow only the direct-share side to this organization.
        org_rows = rows(call('/organizations/' + ident(org) + '/shared-knowledge-bases'))
        shared &= {ident(k['knowledge_base']['id']) for k in org_rows
                   if k.get('is_mine') is False and not k.get('source_from_agent') and k.get('share_id')}
    if own & shared:
        raise ValueError('Conflicting ownership, refresh discovery')
    return own, shared


def search(call, ids, query):
    ids = sorted(set(ident(i) for i in ids))
    if not ids or not query.strip():
        raise ValueError('An explicit nonempty target set and query are required')
    hits = rows(call('/knowledge-search', {'query': query, 'knowledge_base_ids': ids, 'match_count': 8}))
    verified = []
    for hit in hits:
        doc = ident(hit['knowledge_id'])
        kb = hit.get('knowledge_base_id')
        if not kb:
            detail = call('/knowledge/' + doc)['data']
            if detail['id'] != doc:
                raise ValueError('Document mismatch')
            kb = detail['knowledge_base_id']
        if kb not in ids:
            raise ValueError('Unverified result scope, no output')
        verified.append({'kb': kb, 'document': doc, 'chunk': hit.get('id'), 'content': hit.get('content', '')})
    return verified


def text_chunks(call, kb, doc):
    detail = call('/knowledge/' + ident(doc))['data']
    if detail['id'] != doc or detail['knowledge_base_id'] != ident(kb):
        raise ValueError('Document binding changed')
    seen, items, total = set(), [], None
    for page in range(1, 1001):
        p = call('/chunks/' + doc + '?page=%d&page_size=100&chunk_type=text' % page)
        if total is None:
            total = int(p['total'])
        if p['page'] != page or p['total'] != total:
            raise ValueError('Pagination changed')
        data = rows(p)
        for row in data:
            if row['knowledge_base_id'] != kb or row['knowledge_id'] != doc or row['id'] in seen:
                raise ValueError('Chunk binding or pagination mismatch')
            seen.add(ident(row['id']))
            items.append((int(row['chunk_index']), row['id'], row['content']))
        if len(items) == total:
            return [v[2] for v in sorted(items)]
        if not data or len(items) > total:
            break
    raise ValueError('Incomplete pagination, no partial text returned')


def run(call, args):
    own, shared = discover(call, args.org)
    if not args.kb:
        if args.query or args.read_first or args.separate:
            raise ValueError('Select authorized IDs with --kb before searching')
        return {'own': sorted(own), 'direct_shared': sorted(shared)}
    selected = set(map(ident, args.kb))
    if not selected <= own | shared:
        raise ValueError('One or more requested KBs are missing or disallowed. Search stopped.')
    groups = [selected] if not args.separate else [{x} for x in sorted(selected)]
    result = []
    for group in groups:
        hits = search(call, group, args.query or '')
        record = {'requested': sorted(group), 'hits': len(hits), 'matched_kbs': sorted({h['kb'] for h in hits})}
        if args.read_first and hits:
            parts = text_chunks(call, hits[0]['kb'], hits[0]['document'])
            record['first_document_text_chunks'] = len(parts)
            if args.show_content:
                record['text_chunks'] = parts
        if args.show_content:
            record['verified_hits'] = hits
        result.append(record)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--org', help='Narrow direct shares to one known organization')
    parser.add_argument('--kb', action='append', help='Repeat for each authorized KB')
    parser.add_argument('--query')
    parser.add_argument('--separate', action='store_true', help='One search per KB')
    parser.add_argument('--read-first', action='store_true', help='Page through text chunks of the first hit per search')
    parser.add_argument('--show-content', action='store_true', help='Print sensitive content. Only use on a trusted console.')
    args = parser.parse_args()
    try:
        call = client(os.environ.get('WEKNORA_API_ROOT', ''), os.environ.get('WEKNORA_SPACE_KEY', ''))
        print(json.dumps(run(call, args), ensure_ascii=False, indent=2))
    except HTTPError as exc:
        sys.exit('WeKnora HTTP %d on %s. No credential fallback.' % (exc.code, urlsplit(exc.url).path))
    except (URLError, OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(str(exc) if type(exc) is ValueError else 'Request or response check failed: ' + type(exc).__name__)
