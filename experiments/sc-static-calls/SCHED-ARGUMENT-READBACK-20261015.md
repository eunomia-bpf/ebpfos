# Scheduler regression argument readback

| Group | Size | Finding | Repaired/admitted here |
|---|---:|---|---:|
| Original WK fixed-memory losses | 4 | Original code bytes and normalized ELF relocations identical; generated callers changed | 0/0 |
| Current writer-contract group | 5 | Existing inference emits zero trusted formals on all five retained terminal inputs | 0/0 |
| Lock input native views | 3 paired roots | Two same-size52-field `rq` records are non-equivalent; none of three pointer candidates matches the complete source graph | 0/0 |

[Every paired body/caller](SCHED-ARGUMENT-READBACK-20261015-functions.csv), [five input probes](SCHED-ARGUMENT-READBACK-20261015-contracts.csv), [counts](SCHED-ARGUMENT-READBACK-20261015-counts.csv), [identities](SCHED-ARGUMENT-READBACK-20261015-identities.csv).

WK183356's four calls reject typed kernel objects at writable fixed-memory formals before checking the originals. For `_raw_spin_rq_lock_irqsave`, the old caller's direct storage input becomes `bpf_this_cpu_ptr` yielding `ptr_rq`; the rejection is the existing typed-write-authority check. This localizes the measured difference to generated argument supply/contract composition, without identifying a causal commit or dismissing the lost admissions. U's pushed CPU-selection repair recovers two other losses and advances `task_rq_unlock` to this writer-contract class. The remaining generated NULL case is separate. [WK paired inputs](../../archive/history/wk-runs/wk-sched-compiler-refresh-20261015T183356Z/own-loss-input-readback.md), [U's complete comparison](../../archive/experiments/u-imports/percpu-selection-order-20261015/analysis.md).

The existing native-forwarder proof also refuses ambiguous enclosing views: native `rq` IDs75656/75657 both have2944 bytes/52 fields, but full native equivalence is false and complete source matching fails. This is an additional missing proof, not a demonstrated sole cause of inference0. No record merge, inferred caller trust, field permission or verifier change is introduced. Checked writer interfaces and consistent source/native views remain required. P's newer coherent image is outside this old-image readback and receives no predicted credit here.

Raw: `results/sc-sched-argument-readback-20261015/evidence.tar.gz` retains five SHA-checked derived terminal inputs, eight compressed paired ELFs, the completed WK KVM records, exact diagnostic source/tool/header closure and failed preparations. No new guest, whole-image round, canonical IR/BTF/image copy or execution claim. The first live-unit lookup raced WK's retirement; the retained ZIP supplies the exact inputs. Missing-input helper crashes and the unavailable optional Python ELF package are diagnostic preparation failures, followed by successful five-input probes and a standalone ELF readback.
