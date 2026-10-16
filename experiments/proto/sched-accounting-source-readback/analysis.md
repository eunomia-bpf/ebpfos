# Interrupted preparation, 2026-10-16

Raw `results/proto-sched-accounting-body-cost-20261016-01/work/` contains only
`selected.bc.gz` and `selected.ll.gz`: five functions extracted by
`llvm-extract-18` / `llvm-dis-18` from RT's retained137-original
`closed-component/component-final.bc` (SHA198de01028c5d5cc535308b3604aa618d586d629890bc5a86b84dbbe96cb148b).
No canonical whole-image data was copied. The committed CSV records readback,
not execution. All five are admitted in completed WK225224Z; that prior result
is not a new load. The native source remains unchanged. No product code,
compiler change, KVM run, timing result, live binding or verifier change.

The idle bodies' dynamic index6/5 selects I/O-wait/idle counters. Existing
pre-load write rows cover exactly offsets149448/149456 (eight bytes each) of
native per-CPU type27547; the steal row is149464/8. Those destination rows
alone establish no stored-value, lifetime, input-context or concurrency proof.
The two task predicates read flags or the volatile on-runqueue value and retain
source-required NULL failure paths. This cancelled setup is not a measured
question and must not be presented as a speed improvement.

The cited raw output has been retired after its analysis/extract were pushed;
[cleanup receipt](../sched-machine-path/cleanup.md) retains paths and counts.
