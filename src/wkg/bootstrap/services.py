"""Production composition. Tests may pass explicit service objects to create_app."""

from wkg.adapters.weknora.knowledge.client import Native
from wkg.application.knowledge.service import Knowledge
from wkg.bootstrap.management import management  # noqa: F401
from wkg.infrastructure import billing, receipts, sessions

knowledge = Knowledge(sessions, receipts, Native, billing.admission)
