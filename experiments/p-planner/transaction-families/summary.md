# Complete handle-family references (2026-10-02)

The prior `p-plan-1` contract named families on combined-cut field crossings
but defined them only for the local cut. It also classified imported provider
calls as `handle_call` without any family reference. Consumers of the combined
plan could not resolve those groupings.

The planner now emits `transaction_families` in both cuts and assigns each
imported handle call an `import_<callee>` family with its candidate provider.
Every handle site has a family reference; each cut's family site sum equals
its `split.handle_call` count:

| Object | Local handle sites / families | Combined handle sites / families |
| --- | ---: | ---: |
| eventfd | 21 / 4 | 30 / 5 |
| pipe | 198 / 12 | 207 / 11 |
| brd | 4 / 2 | 2 / 1 |
| dummy | 4 / 4 | 4 / 4 |

The original before/after crossing counts, split counts, and same-build BTF
comparison are unchanged. The existing 337-candidate coverage screen still
certifies zero objects. Regenerated raw plan and per-family checks:
`results/p-transaction-families-20261002/`. The committed
`contract.yaml` has the new references. These are grouping proposals; a
provider name does not establish a typed binding, atomicity, lock scope,
pointer lifetime, verifier admission, or component execution. No new guest
run was made. Arena compat supplies isolation, not verification.
