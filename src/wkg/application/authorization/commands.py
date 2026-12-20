"""Policy validation and shared access to native scope checks."""

from wkg.application.knowledge.catalog import catalog
from wkg.domain.common import check, ident
from wkg.domain.grants import FIELDS


def probe(factory, p, shared=False, write=False, runtime=None):
    params = {**p, "allow_shared_read": shared, "allow_write": write}
    if runtime:
        params.update(runtime)
    api = factory(params)
    try:
        return catalog(params, api)[0]
    finally:
        api.close()


def apply(store, probe, d, actor, runtime=None, guard=None):
    act = d["action"]
    check(
        act in FIELDS
        and not set(d) - set(FIELDS[act].split()) - {"op_id", "action", "expected_version", "id"}
    )
    op, id, actor = map(ident, (d["op_id"], d["id"], actor))
    ver = d["expected_version"]
    check(type(ver) is int and ver >= 0)
    return store.transact(d, actor, probe, runtime, guard)
