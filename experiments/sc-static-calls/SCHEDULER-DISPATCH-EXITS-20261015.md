# Scheduler checked-dispatch exits, 2026-10-15

| Rule / group | Advanced; admitted; lost | Differential check |
| --- | --- | --- |
| Scheduler checked failure exit: 152 calls, 117 owners in the 159-function class | 152 paths updated; original admissions unmeasured; 0 lowering losses | All 159 bodies LLVM-valid; stock exceptions 152→0; 52 typed address uses unchanged |
| Equivalent registered provider: 1,006-function source class, 1,421 calls | 4 calls / 4 trace wrappers; admissions unmeasured; 0 losses | Actual-image lowerings 178→182; all source prototype IDs and reference rows retained |
| Representative typed caller, KVM load | 1 paired PoC admission; original admission unmeasured | Stock throw -524→terminal 0; live heap reference -22; released reference 0; executions 0 |

The compiler selects the existing registered terminal UD2 encoding when native ORC tables are absent or the body is callback-reachable; supported stock exception paths remain available. Both exits stay visible to the normal verifier, including resource checks. Caller optimization promises are invalidated without removing parameter bounds, ownership or lifetime contracts. Equivalent providers require complete source graphs, qualifiers/tags and contract-bearing names, followed by actual-image signature/argument checks. No new KOperation, provider registration or kernel change.

Evidence: [counts](SCHEDULER-DISPATCH-EXITS-20261015-counts.csv), [all scoped sites](SCHEDULER-DISPATCH-EXITS-20261015-sites.csv), [function deltas](SCHEDULER-DISPATCH-EXITS-20261015-functions.csv), [KVM loads](SCHEDULER-DISPATCH-EXITS-20261015-kvm.csv), [identities](SCHEDULER-DISPATCH-EXITS-20261015-identities.csv). LLVM/Clang18.1.3, frozen source4e91120c34c2d0777193261166fc1e05bcbba6c5; actual common-context Linux7.1.8#6, 4CPU/1GiB KVM. The load comparison shares type/provider recovery and varies the failure exit. Final regenerated objects equal the guest inputs. Host checks: 345 terminal, 301 stock-status, 19 signature and 32 NULL controls; 704 native result matches and 13 status refusals across 11 shapes.

Raw: `results/sc-dispatch-exits-20261015/`, including `evidence.tar.gz`, three compressed guest families and all failed preparation receipts. Earlier families stopped at a read-only context slot or a same-named task-pointer type mismatch before the intended resource check; neither is credited. The final heap allocation/drop pair reaches that check. Initial broad signature expansion changed two old proof IDs; the final fallback preserves every old ID. Failed build/link/preparation attempts remain diagnostic.

WK owns original module admission and closure acceptance; neither is measured here. Nine source/native reference-graph conflicts remain refused (14 scheduler uses). P can reuse the unchanged common catalog/image; published eBPF entry lifetimes and real-entry execution remain separate obligations. No canonical image/IR/BTF was copied.
