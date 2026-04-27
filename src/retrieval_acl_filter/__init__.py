"""retrieval_acl_filter -- enforce document ACLs after retrieval, before prompting.

Public surface (mirrors the JS sibling, plus a Pythonic ``filter_documents``
alias since ``filter`` would shadow the builtin):

    from retrieval_acl_filter import (
        filter_by_acl,
        filter_documents,
        explain_acl_drop,
        AclDecision,
    )
"""

from .acl import (
    AclDecision,
    explain_acl_drop,
    filter_by_acl,
    filter_documents,
)

# JS-name aliases for cross-language search-and-port parity.
filterByAcl = filter_by_acl
explainAclDrop = explain_acl_drop

__version__ = "0.1.0"
VERSION = __version__

__all__ = [
    "VERSION",
    "AclDecision",
    "explainAclDrop",
    "explain_acl_drop",
    "filterByAcl",
    "filter_by_acl",
    "filter_documents",
]
