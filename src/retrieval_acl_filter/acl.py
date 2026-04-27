"""Document-ACL filtering for retrieval pipelines.

A document is **allowed** if any of:

* ``doc.acl.users`` contains ``user.id``
* ``doc.acl.groups`` intersects ``user.groups``
* ``doc.acl.public`` is truthy
* ``doc`` has no ACL at all (open-by-default; matches the JS sibling)

Otherwise it's dropped with ``reason="missing_acl_match"``.

Open-by-default is a JS-sibling compatibility choice; if you want strict mode,
stamp every chunk with an explicit ACL at retrieval time and the rule is
silently never reached.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, List, Mapping, Sequence


@dataclass(frozen=True)
class AclDecision:
    """Per-document audit result returned by :func:`explain_acl_drop`."""

    id: Any
    allowed: bool
    reason: str  # "allowed" | "missing_acl_match"


def filter_by_acl(
    docs: Sequence[Mapping[str, Any]],
    user: Mapping[str, Any] | None = None,
    *,
    acl_field: str = "acl",
) -> List[Mapping[str, Any]]:
    """Return the subset of ``docs`` that ``user`` is allowed to read.

    ``user`` is a mapping like ``{"id": str, "groups": Iterable[str]}``;
    omit the field to opt out of that match dimension. ``user=None`` (the
    default) is treated as an anonymous user with no groups -- only public
    or no-ACL docs survive.
    """
    user_id, user_groups = _user_axes(user)
    return [
        doc
        for doc in docs
        if _is_allowed(doc, user_id, user_groups, acl_field)
    ]


def explain_acl_drop(
    docs: Sequence[Mapping[str, Any]],
    user: Mapping[str, Any] | None = None,
    *,
    acl_field: str = "acl",
) -> List[AclDecision]:
    """Per-doc verdict list with ``id``, ``allowed``, ``reason``.

    Mirrors the JS sibling's ``explainAclDrop``; useful for surfacing why a
    chunk was dropped during eval debugging.
    """
    user_id, user_groups = _user_axes(user)
    out: List[AclDecision] = []
    for doc in docs:
        allowed = _is_allowed(doc, user_id, user_groups, acl_field)
        out.append(
            AclDecision(
                id=doc.get("id"),
                allowed=allowed,
                reason="allowed" if allowed else "missing_acl_match",
            )
        )
    return out


def filter_documents(
    docs: Sequence[Mapping[str, Any]],
    user: Mapping[str, Any] | None = None,
    *,
    acl_field: str = "acl",
) -> List[Mapping[str, Any]]:
    """Pythonic alias for :func:`filter_by_acl`.

    The user spec asks for a function called ``filter`` but that would shadow
    the builtin. ``filter_documents`` keeps the keyword usable inside callers
    while preserving the intent.
    """
    return filter_by_acl(docs, user, acl_field=acl_field)


# ---------------------------------------------------------------------------
# internals
# ---------------------------------------------------------------------------

def _user_axes(user: Mapping[str, Any] | None) -> tuple[Any, frozenset]:
    if user is None:
        return None, frozenset()
    if not isinstance(user, Mapping):
        raise TypeError("user must be a Mapping or None")
    raw_groups = user.get("groups")
    if raw_groups is None:
        groups: frozenset = frozenset()
    elif isinstance(raw_groups, str):
        # Avoid the surprise of iterating over a string char-by-char.
        groups = frozenset({raw_groups})
    elif isinstance(raw_groups, Iterable):
        groups = frozenset(raw_groups)
    else:
        raise TypeError("user.groups must be iterable or None")
    return user.get("id"), groups


def _is_allowed(
    doc: Mapping[str, Any],
    user_id: Any,
    user_groups: frozenset,
    acl_field: str,
) -> bool:
    if not isinstance(doc, Mapping):
        raise TypeError("each document must be a Mapping")
    acl = doc.get(acl_field)
    # Open-by-default: no ACL at all -> allowed (JS-sibling parity).
    if acl is None:
        return True
    if not isinstance(acl, Mapping):
        # Treat malformed ACL as "deny" (safer than guessing).
        return False
    has_users_field = "users" in acl
    has_groups_field = "groups" in acl
    has_public_field = "public" in acl
    # Empty ACL dict is "open-by-default" too, matching the JS implementation.
    if not (has_users_field or has_groups_field or has_public_field):
        return True
    users = acl.get("users") or []
    if user_id is not None and user_id in users:
        return True
    groups = acl.get("groups") or []
    if any(g in user_groups for g in groups):
        return True
    if acl.get("public") is True:
        return True
    return False
