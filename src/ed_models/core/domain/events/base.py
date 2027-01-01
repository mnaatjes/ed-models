"""Base journal event model composed from generated SDD output.

Governed by ADR 0001, ADR 0002, and RFC 0001.
"""

from ed_models._generated.events.models import JournalEvent

__all__ = ["JournalEvent"]
