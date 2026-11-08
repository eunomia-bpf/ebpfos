# A select condition was mistaken for the selected value's origin

Following every operand of an LLVM instruction is not a sound value-origin analysis. A pointer used to choose a branch or compute an index need not be the pointer or allocation value that the resulting expression carries.

## What happened

On 2026-10-06 [12f25e9d](https://github.com/eunomia-bpf/ebpfos/commit/12f25e9d) corrected the [M2 census's value-flow record](../history/m2-busybox-unified-rounds.md). Ptrtoint ancestry had followed select conditions; allocation-result tracing had followed both select conditions and GEP indexes. Five fixtures include three reproduced false positives: pointer-derived conditions choosing integer flags, allocation-derived conditions choosing existing pointers, and an allocation address used only as an unrelated GEP index. Following select value arms and the GEP base fixed these labels; positive value stores remained detected. The 1,012-root census and existing projected KVM outcomes had no count movement. Raw: `results/m2-idiom-value-flow-20261006.tar.gz`. This was read-only measurement analysis, with no new KVM execution or admission.

## Root cause

The record identifies operand-role confusion. Inference: control or address dependence was being treated as transfer of the underlying value, producing false tagging and allocation-sink candidates.

## Options and trade-offs

All-operand traversal is simple and overreports related operations; it cannot establish pointer origin or ownership. LLVM-role-aware use/def propagation takes modest compiler analysis and leaves unknown joins explicit. A separate control-dependence analysis can retain useful relationships without granting value authority. This fits [Design P2/P3/P4 and source-derived write analysis](../../docs/design.md), without changing Linux addresses or stock verifier facts. A corrected census predicts neither admission gain nor performance.

## Decision and rule location

The C++ census was corrected. [Design Verification](../../docs/design.md) requires real pointer origin and lifetime; [implementation](../../docs/implementation.md) prioritizes measured compiler failure clusters rather than new censuses. The false-positive examples are repaired, while general origin analysis remains a compiler obligation.

## Notice it early

For each propagated fact, identify whether the operand supplies a value, selects it, or indexes another base. Include negative conditions/indexes beside positive selected-pointer and allocation-store fixtures.

## Nullability recurrence, 2026-10-12

The [selected-pointer control/CSV](../archive/experiments/u-imports/selected-pointer-20261012.md)
uses the selector as conditional NULL evidence for its exact value arm, while
keeping origin accounting on the value operands. In `p ? p : &fallback`,
both feasible arms have evidence; testing a different pointer, selecting the
opposite edge or reloading the pointer does not. The shared caller/store rule
adds no source instructions or read-side field permission. Seven additional
image arguments remain blocked by unresolved callees, with zero original
admission gains and no new BusyBox-path candidate. The primitive-pointer
fixture admits before and after because probe reads already protect invalid
addresses; its newly inferred tag adds a checked caller obligation, not an
admission. All33 KVM contract controls pass, including selected matching and
wrong-pointee branches, and2048 source results match separate native Linux.
