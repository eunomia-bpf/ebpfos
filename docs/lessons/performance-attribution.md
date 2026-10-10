# Call-shape and noisy timings did not establish product speed

A direct call in source, a small timestamp difference or more observed calls does not establish near-native performance for the compiled kernel.

## What happened

[5eb00ad5](https://github.com/eunomia-bpf/ebpfos/commit/5eb00ad5), 2026-07-27, records that `tsc=reliable` did not select TSC over kvm-clock; the failed clocksource preflight supplied no measurements. The [execution study](../history/before-end-state/execution-model.md) explicitly studies call shape rather than latency. October [runtime history](../history/runtime-before-end-state/README.md) retains overlapping timing ranges without claiming speedups. [Native cohort rounds](../history/runtime-before-end-state/NATIVE-COHORT.md) report scheduling/window differences rather than causal execution gains. Current [PX2 tail-call lesson](px2-native-tailcall-comparison.md) records different native/BPF call optimization.

The 2026-10-10 [cold-error outlining control](../../experiments/proto/cold-error-outlining/README.md)
retained a paired all-error penalty of 4.396 cycles per input in its initial
512-input KVM guest and 27.845 cycles in a 4,096-input guest. Both matched
all outputs; hot/rare timing spreads included zero. Batch size, actual JIT
and private-stack addresses, and measurement windows changed together. The
penalty cannot be assigned solely to the extra call or extrapolated as a
universal call cost. Raw: `results/proto-cold-error-outlining-20261010/` and
`results/proto-cold-error-outlining-long-20261010/`. Stack movement and unchanged
verifier states remain separately observed facts.

The 2026-10-03 [70f9e6ab](https://github.com/eunomia-bpf/ebpfos/commit/70f9e6ab) control rejected an actual mixed-clock comparison. On matched inputs, concurrent per-call timing improved 14.9%, single-CPU timing moved +0.1%, and BusyBox elapsed time moved +7.3%; the commit explicitly claimed no BusyBox speedup. On 2026-10-06, [runtime timing notes](../history/runtime-before-end-state/README.md) retained negative HPET slope estimates and watchdog timeouts even after increasing to 64 sub-batches. Stage costs were non-additive and the historical 13–14 ns body was a different fixture. Raw: `results/s-composed-perf-20261003/canonical-twelve-diagnostics-*/` and the dated HPET sample record linked from that archive. Matching output validates the tested behavior, not the causal attribution of noisy timing or end-state performance.

Older setup-window, FUSE baseline, cache-policy and lifecycle comparisons belong to the [historical evaluation summary](historical-evaluation-harnesses.md). Their [published detailed review](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/lessons/performance-attribution.md) retains the negative and mixed comparisons and the unmeasured causal claims. Those external ratios supplied no current compiler speed evidence; the kernel clocksource and compiled-body controls above remain separate.

## Root cause

The 2026-10-06 [92ba0f9f longer-sample record](https://github.com/eunomia-bpf/ebpfos/blob/92ba0f9f/experiments/s-composed-perf/README.md#retain-longer-hpet-samples-and-their-raw-durations-2026-10-06) measured unchanged kernel, compiler entry and providers with 64 rather than eight checked sub-batches. The packed-bridge median changed 131.724→58.431 ns and pointer 63.375→55.620 ns; these were sampling changes, not code speedups. Per-ioctl CPU pinning stayed at 2,048/4,096 calls. All 31 post-warmup pairs, negative slopes, raw durations and watchdog timeouts remained; raw sums and derived invocation counts were checked. Three four-vCPU KVM guests completed. Evidence: `results/s-long-batches-20261006.tar.gz`; seven host format/consistency tests also reproduced old-format medians. Longer aggregate sampling narrowed ranges but left substantial noise. It cost measurement time rather than changing source fidelity or stock admission, and cannot turn nonadditive stage loops into a full-call cost decomposition.

Inference: timer identity, ABI glue, compiler optimization and host scheduling can dominate the effect attributed to a lowering.

## Options and trade-offs

Microbenchmarks are cheap and isolate one mechanism, but can omit entry cost or compare different work. Same-source, same-machine end-to-end tests plus disassembly and actual timer configuration cost more effort and support P6. Reporting bounded distributions and confounders is honest; no new timer/provenance gate is required without a concrete measurement need. Stock admission and semantic fidelity remain separate prerequisites.

## Decision and rule location

[Design Performance](../design.md) compares against the same Linux source; [AGENTS.md](../../AGENTS.md) requires honest real evidence.

## Notice it early

Inspect native and BPF disassembly, clocksource, caller glue, work per sample and timing spread before assigning a causal gain.

## Related lessons

[measurement identity drift](measurement-identity-drift.md), [workload oracle boundaries](workload-oracle-boundaries.md), [px2 native tailcall comparison](px2-native-tailcall-comparison.md).
