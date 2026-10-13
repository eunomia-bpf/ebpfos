# Finite selectors on the shared sorting path

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Prove every finite literal selector variant before ordinary helper inlining; remove an exhaustive switch's unreachable default | 0 originals; eight `do_swap` edges removed from existing `__sort_r` variants 86/103 | Full callback suite passes, including nine new host boundaries; scoped KVM loads both stop before body checking at unsized `UNKNOWN` argument 0; execution untested |

`do_swap` blocks 13,272 compiled functions in completed WK `212637`
(overlapping reach: 1,584 CORE / 843 BusyBox). Its open callback interface
remains open. The actual prepared variants from WK `025513` supply only
selectors 0/1/2. Both variants compile before/after; their real comparator
bodies remain. Swap loops, writes and caller argument obligations remain.
No new native entry, KOperation, verifier change or full-image run.

Raw: `results/sc-literal-selectors-20261013/`; [key data](literal-selectors-20261013.csv).
It retains the five-hub ranking, five selected source bodies, frozen compiler,
paired pipeline outputs, two KVM verdicts (379/382 submitted slots; seven
instructions processed each), failed setup/control attempts and publication
records. Image `11d33b167c3e`; LLVM 18.1.3; unchanged verifier limits.
WK acceptance and original admission gains remain pending. P owns bulk
registration; the next observed sorting barrier is V's buffer argument contract.
