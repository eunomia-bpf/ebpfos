# Current call barriers — October 14

| Group / candidate rule | Functions | CORE / image / BusyBox source reach | Newly admitted | Differential |
|---|---:|---:|---:|---|
| Unknown callback writer | 88 roots | 1,580 / 14,894 / 853 | 0 | Not run |
| Missing callback prototype | 14 roots | 1,576 / 14,858 / 840 | 0 | Not run |
| Parameter flow | 3 roots | 2 / 4 / 4 | 0 | Not run |
| Guarded writer addresses: candidate withheld | 298 writers | 1,597 / 14,944 / 899 | 0 | Not run |
| Leading indirect reader: `__const_udelay` | 1 reader | 1,583 / 14,889 / 841 | 0 | Not run |
| Leading ops field: `clocksource.read` | 23 readers | 1,581 / 14,888 / 843 | 0 | Not run |
| Leading static binding: `apic_call_send_IPI_mask` | 4 calls | 1,577 / 14,857 / 838 | 0 | Not run |

[Complete ranking and scoped data](CURRENT-CALL-GROUPS-20261014.csv) use M2's
`core.py:reachability` on [WK's completed open-boundary graph](../../archive/history/wk-runs/wk-busybox-open-scope-20261014T200028Z-result/analysis.md).
The 105 indirect failures are grouped exclusively by first applicable cause;
reach counts overlap and describe source dependencies, not predicted admissions.
Seventeen independent reverse traversals agree. Root universes: 1,924 CORE,
20,965 image and 1,012 executed functions. No new SC admission loss appears in
that WK comparison; the five remaining compilation losses stay tracked separately.

C++ queries check the complete 298-writer group: 904 saved unmapped sites,
2,800 current stores, 42 pointer-select occurrences, zero proved constant
selectors or excluded PHI inputs. The complete 20-function per-CPU follow-up
retains 62 actual inputs, with 34/28 proved data spans at widths 4/28;
the integer-loaded chunk-pointer producer remains unproved. Module MC parsing
succeeds without diagnostics but retains executable writes outside bindings.
No trampoline bytes are decoded, compiled or emulated. No product rule follows.

Raw sources, commands, outputs and audit: `results/sc-core-call-domains-20261014/evidence.tar.gz`.
Queries use compiler source `078c88e65f36`, LLVM 18.1.3 and WK's prepared blob
`4ba598f642f2` in place; these differ from the saved ranking stage. No canonical
IR/BTF/image copies, full run, KVM load, execution or newly closed set. WK's next
barrier table and closure-complete count remain the acceptance measurement.
