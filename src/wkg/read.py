from wkg.application.knowledge.read import listing, meta, page_data, read_doc, search  # noqa: F401
from wkg.application.knowledge.read import read as _read
from wkg.domain.knowledge import filtered  # noqa: F401
from wkg.infrastructure import sessions


def read(api, p, name, args):
    return _read(sessions, api, p, name, args)
