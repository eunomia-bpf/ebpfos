"""Retired source-snapshot cleanup compatibility for the shared checkout.

Queue raw output and in-place build products stay where their owners wrote them.
This command performs no queue export, source capture or filesystem deletion.
"""


def gc(home=None, *, dry_run=False):
    """The retired snapshot producer has no outputs to collect."""
    return []
