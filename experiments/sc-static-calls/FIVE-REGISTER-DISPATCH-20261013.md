# Five-register callback dispatch

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Inline a closed five-argument dispatch switch into its consumer; keep real target calls and their original prototypes | 0 originals; shared five-argument consumer admits; WK pending | 8,704 native/eBPF observations match; 25 functions load on L1 and canonical stock, 463 processed instructions; six-argument calls refuse |

This removes the extra selector formal on the path to
`fwnode_property_read_int_array`: WK ranks it at 13,275 overlapping compiled
blockers, 1,584 CORE and 843 BusyBox roots. Its two original calls use five
arguments. Their open writer/producer ledger remains unchanged in the scoped
before/after check; no original closure gain follows yet.

The existing shared ops differential includes both targets, NULL and all five
argument-producing effects. Real targets remain separate bodies; the actual
consumer owns the inlined dispatcher in field publication metadata. No native
entry, KOperation, verifier change or full-image run.

Raw: `results/sc-five-register-dispatch-20261013/` (compressed).
[Counts/refusals](five-register-dispatch-20261013.csv),
[1,536 five-argument pairs](five-register-dispatch-cases-20261013.csv).
The initial runner-name refusal, six-argument BTF-generation failures and
dispatcher-number expectation failure are retained.
