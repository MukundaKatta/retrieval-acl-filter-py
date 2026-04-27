"""Tests for the retrieval_acl_filter public surface."""

from __future__ import annotations

import pytest

from retrieval_acl_filter import (
    AclDecision,
    explain_acl_drop,
    filter_by_acl,
    filter_documents,
)


DOCS = [
    {"id": "pub",     "acl": {"public": True}},
    {"id": "alice",   "acl": {"users": ["alice"]}},
    {"id": "eng",     "acl": {"groups": ["eng"]}},
    {"id": "execs",   "acl": {"groups": ["execs"]}},
    {"id": "no_acl"},                     # missing acl key -> open-by-default
    {"id": "empty_acl", "acl": {}},       # empty acl dict -> open-by-default
]


def _ids(docs):
    return [d["id"] for d in docs]


def test_filter_by_acl_allows_public_and_no_acl_for_anonymous():
    out = filter_by_acl(DOCS, user=None)
    assert "pub" in _ids(out)
    assert "no_acl" in _ids(out)
    assert "empty_acl" in _ids(out)
    assert "alice" not in _ids(out)
    assert "eng" not in _ids(out)


def test_filter_by_acl_allows_user_id_match():
    out = filter_by_acl(DOCS, {"id": "alice"})
    assert "alice" in _ids(out)


def test_filter_by_acl_allows_group_match():
    out = filter_by_acl(DOCS, {"id": "bob", "groups": ["eng"]})
    assert "eng" in _ids(out)
    assert "execs" not in _ids(out)


def test_filter_by_acl_drops_when_no_match():
    out = filter_by_acl(DOCS, {"id": "carol", "groups": ["sales"]})
    ids = _ids(out)
    assert "execs" not in ids
    assert "alice" not in ids
    assert "eng" not in ids
    # Public + no-acl + empty-acl always survive.
    assert "pub" in ids
    assert "no_acl" in ids
    assert "empty_acl" in ids


def test_filter_by_acl_groups_iterable_can_be_set():
    out = filter_by_acl(DOCS, {"id": "x", "groups": {"eng"}})
    assert "eng" in _ids(out)


def test_filter_by_acl_string_groups_is_treated_as_single_group():
    # Guard against accidental iteration over chars of a string.
    out = filter_by_acl(DOCS, {"id": "x", "groups": "eng"})
    assert "eng" in _ids(out)


def test_filter_by_acl_custom_acl_field_name():
    docs = [{"id": "a", "permissions": {"users": ["alice"]}}]
    out = filter_by_acl(docs, {"id": "alice"}, acl_field="permissions")
    assert _ids(out) == ["a"]


def test_explain_acl_drop_returns_per_doc_decisions():
    out = explain_acl_drop(DOCS, {"id": "alice"})
    assert all(isinstance(d, AclDecision) for d in out)
    by_id = {d.id: d for d in out}
    assert by_id["alice"].allowed is True
    assert by_id["alice"].reason == "allowed"
    assert by_id["execs"].allowed is False
    assert by_id["execs"].reason == "missing_acl_match"


def test_filter_documents_alias_matches_filter_by_acl():
    user = {"id": "alice", "groups": ["eng"]}
    assert _ids(filter_documents(DOCS, user)) == _ids(filter_by_acl(DOCS, user))


def test_filter_by_acl_malformed_acl_is_denied():
    docs = [{"id": "weird", "acl": "should-be-a-mapping"}]
    out = filter_by_acl(docs, {"id": "alice", "groups": ["all"]})
    assert out == []


def test_filter_by_acl_rejects_non_mapping_doc():
    with pytest.raises(TypeError):
        filter_by_acl(["not-a-doc"], {"id": "x"})  # type: ignore[list-item]


def test_filter_by_acl_rejects_non_mapping_user():
    with pytest.raises(TypeError):
        filter_by_acl(DOCS, "not-a-user")  # type: ignore[arg-type]


def test_filter_by_acl_rejects_non_iterable_groups():
    with pytest.raises(TypeError):
        filter_by_acl(DOCS, {"id": "x", "groups": 42})  # type: ignore[arg-type]


def test_explain_acl_drop_has_one_entry_per_input():
    out = explain_acl_drop(DOCS, None)
    assert len(out) == len(DOCS)


def test_js_alias_names_are_exported():
    from retrieval_acl_filter import explainAclDrop, filterByAcl

    assert filterByAcl is filter_by_acl
    assert explainAclDrop is explain_acl_drop
