# page-zero-word8: next C version in the existing agent experiment

The complete 2060 cohort withdraws the preceding memset version: median
candidate-minus-control build seconds +19.257882332. Its actual BPF lowering
stores one qword and updates the pointer/counter/branch every eight bytes.
This distinct version shares that loop overhead across eight qword stores
(64 bytes); volatile stores prevent folding back to the tested intrinsic.
Expected benefit is lower BPF loop overhead. Native clear_pages remains the
strong control and may still win. Admission or an admitted complete negative
cohort is informative about this source route; neither implies a global claim.
This is an iteration within plan.md, not a replay of 2060 or a new profiler.
The earlier two admission failures did not change the experiment's expected
answer; this iteration responds to the first complete contradictory timing.

Semantic argument: both allocator callers pass one contiguous buddy range.
In the guarded frozen x86_64 direct-map configuration, PAGE_SIZE is4096 and
page_address is page aligned. The positive count yields exactly64 groups per
page; each group writes exactly eight adjacent aligned u64 zeroes and moves
64 bytes. The complete write set and final bytes equal the original page loop.
Unsigned-long multiplication cannot overflow for positive int counts on this
configuration, including every legal order. Non-positive counts write nothing.
The original KASAN disable/enable interval and other-config per-page fallback
remain. The allocator owns these pages during initialization; this argument
assumes the original valid-page/lifetime/exclusion contract, not concurrent
observation of partially initialized memory or arbitrary pointers. No extra
check, helper, grant, state, migration, verifier or provider change is added.
Static reasoning is not an ordinary-verifier verdict or a full site proof.

Use the existing prepare.py producer for kernel_init_pages/mm/page_alloc.c,
mm/.page_alloc.o.cmd, with definitions-word8. Then ordinary/site replay and
report-only review using the same existing route. Only if admitted, use one
five-pair cohort with the identical command/settings in plan.md, its own package
and run name, no profiler. Keep rule remains median(candidate-control)<0 with
existing integrity and publication/restoration passing. No additional gate,
noise rerun or request-error threshold. Retain all service tails/contention.
Elapsed-to-first-kept-gain still starts2026-11-27T12:52:56.768135562Z; none yet.
