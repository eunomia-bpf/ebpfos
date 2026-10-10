# Exact access screen for unavailable nested layouts (2026-10-02)

The same-build E2 IR has **0 exact field-access records** to the 45 unavailable
named one-hop target occurrences in either the consumer or provider
translation unit. The audit includes exact accesses attributed to headers,
not just accesses with a debug location in the unit's own source file.
`contract.yaml` records the consumer/provider counts for native handle imports
with missing nested targets. The target-level report is
`results/p-nested-access-20261002/raw/import-types/layouts/nested-access-checks.tsv`.

This screen does not establish that the pointers are never dereferenced.
Inexact/aliased accesses, transitive calls into other units, and deeper
targets remain unresolved. A fixture with a header-attributed exact access
is counted, while a may-alias access is not. The four cuts and 337-candidate
coverage screen are unchanged. This was a static audit; no guest execution or
verifier admission is claimed.
