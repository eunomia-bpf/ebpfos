# Assembly batch handoff

| Rule / completed work | Functions newly admitted | Differential test |
| --- | --- | --- |
| Address-byte proofs through private direct callers; preserve existing scalar count guards | `__memcpy` in its complete compiled tail-call path; WK count pending | 1,024 separate native/eBPF KVM pairs, zero differences; full copy/fill buffers and returns |
| Address-loop count regression control | No new function; `sha256_ni_transform` admission retained | 1,024 separate native/eBPF KVM pairs, zero differences; independent compression review |

Completed before the whole-image course correction: compiler commits
`a3e3a191`, `a0d81b92`; copy batch `7506c82d`. Copy stock admission is Linux
7.1.8 `#10`, 6,611 instructions at the unchanged 1M limit, states 4/144/77;
four retained subprograms. The frozen original-graph join is 99→100/21,462,
with zero additional unavailable-body releases; it is not a WK measurement.

Raw: `results/p-asm-copy-scalar-20261007.tar.gz`,
`results/p-asm-copy-chain-20261007.tar.gz` (scalar-bound rejection),
`results/p-asm-copy-entry-20261007.tar.gz` (address-byte rejection), and
`results/p-asm-sha-guard-regression-20261007.tar.gz`. The copy archive retains
summaries, body membership, verifier and guest logs, commands, emitted source
graph, same-ledger measurements and compiler diagnostics. These private test
contexts do not admit original kernel callers.

Next: one MC lifting run over every original non-SC lane row, with failures
grouped by instruction family and core reachability, and an assembly IR
overlay for WK. No more per-closure selections or fixtures. WK's STATUS and
the core closure file were not present when this work was committed.
