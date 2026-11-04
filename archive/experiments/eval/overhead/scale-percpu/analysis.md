# Matching per-CPU allocator offsets at real calls

pcpu_block_update now has a native/compiled comparison on 520 common sampled
argument classes. Eight KVM boots in two reversed run orders pass all 24 workload
windows, activate and restore the original function, retain 6,127 call samples
and report zero observer recursion losses. This adds one function to the union:
186/266 have common-class body spans without task suspension, 191 have compiled samples and 205
have active bindings across the separate protocols. [Costs](scale-functions.csv),
[each repeat](scale-function-repeats.csv), [coverage](../../../../../experiments/eval/overhead/scale-coverage.csv).

Earlier runs saw this function but allocated different small per-CPU regions,
so their exact start/end offsets did not match. The added C++ workload creates
eight per-CPU array maps together and closes them in reverse order, for four
rounds. Each map has 16 entries of 16,384 bytes per possible CPU. All 512 elements
are updated and looked up; every byte for all four possible CPUs is checked
against a deterministic pattern. Larger allocations expose common block offsets
through the real allocator. No direct calls to a synthetic function entry,
compiler change, verifier change, native registration or source annotation is
added. All user requests and checked outputs match between arms; mutable kernel
block metadata remains unconstrained beyond the source's actual arguments.

Both repeats have native/compiled class medians 30/30 ns. Equal rounded observed
medians do not establish zero ordinary overhead. Actual roots grow from 64
instructions/162 bytes to 97/285, with nine push/pop and two stack-memory
instructions instead of zero, one more conditional branch, no helper calls,
no generated loop context and no JIT loop-check call.
[Native/JIT counts](scale-code-counts.csv). Ordinary whole-job compiled/native
ratios are 0.947 and 0.417; observed ratios are 4.329 and 0.577.
[Windows](scale-workloads.csv), [ratios](scale-workload-ratios.csv).
The large reversal prevents a throughput speedup or constant compiler-tax claim.
The observation bracket includes probes; their disturbance is not subtracted.

All 14 report CSVs and both code CSVs replay byte-for-byte.
[Readback](readback.csv). Raw output is
`results/u-overhead-arrivals-20261019/percpu-primary/`, with frozen source/inputs,
actual commands and compressed KVM serial/output. The selected lowered body,
field permissions and prepared object/IR are in that parent's
`derived-inputs.zip`; canonical IR/BTF/images are referenced in place. A separate
four-boot pilot passes four windows and retains 1,024 samples, excluded from the
main prices and counts. [Pilot](pilot-summary.csv). The main comparison/diagnostic
total becomes 52 boots/972 checked windows; pilots/admissions/refusals remain
separate. Observation is every entry followed by the existing 128-completion
reservoir per CPU/window, on the same monotonic clock in both forms.
