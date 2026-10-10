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

The [2026-07-28 setup-time review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-build-action-rq2-review-repairs.md) found that the sandboxfs interval omitted the child mount namespace and bind mount. It extended the setup barrier to include that work, replaced a zero-to-ten-millisecond completion polling interval with actual inotify completion, and retained cleanup errors independently. These were host implementation/review repairs before KVM, not demonstrated performance improvements. A matched comparison must include the work each mechanism needs to reach the same usable state.

The June 16–17 [matched baseline review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-osdi-subagent-review-native-baseline-revision.md) and [resource diagnostic](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-17-c5-rusage-nohook-ablation-ledger.md) already exposed this distinction in the retired VFS-hook system. W1, W3 and W4 remained threshold-negative with complete external baselines; only the scoped W2 row was positive. The largest full-suite pass-only/no-hook tail ratio was 1.3064; the report explicitly kept the native-overhead claim unsupported. The diagnostic reported no fault explanation and inferred remaining process CPU cost; it did not isolate a universal hook cost. Raw: `results/eval-osdi/paper/20260617T-eval-c5-rusage-nohook-ablation-v1/`. The [June 18 interpretation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-18-fuse-baseline-and-native-overhead-interpretation.md) retained native-overhead blockers despite favorable comparisons with FUSE. Improving one baseline comparison did not establish near-native Linux performance.

The July 29 [readdir formal review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-rq2-fxmark-readdir-formal-v1-result-review.md) retained an important counterexample to universal benefit: the four-worker shared-directory SELECT/FUSE ratio was 1.018 with interval [0.907, 1.135], despite five other cells having intervals above one. Adjacent condition ratios in shared-directory contention did not isolate one BPF invocation’s cost. Raw results/experiments/fxmark-readdir/20260729T082800Z-fxmark-readdir-formal-v1/ contains 50 boots and 300 cells. The declared verdict remained mixed; neither favorable private-directory scaling nor an unattached interval overlapping stock implied zero overhead or a universal advantage.

The [August 1 official-portal plan](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-rq2-official-xdg-portal-performance-plan.md) explicitly rejected attributing a whole official-portal/namei difference to hook placement: the complete implementations and cache policies were not feature-equivalent. It proposed matched application-visible observations as external-validity evidence, keeping placement causality in separate feature-equivalent experiments and startup/total lifecycle cost outside that interval. This was a declared experiment-design limitation, not a numerical result. The [July 27 FxMark review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-rq2-fxmark-result-review.md) already retained the opposite actual result for cache-hot stat: SELECT/FUSE throughput was 0.314–0.570, with all intervals below one, under one-hour FUSE entry/attribute/negative TTLs. That valid stable-view comparison did not answer update/invalidation behavior or isolate dispatch, fallback and policy costs. Reporting a native/official implementation’s broader service work as a universal placement penalty would change the question.

The [July 16 review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md), FUSE implementation concern 4, specifically identifies disabled cache timeouts and a single-thread baseline, while the operation with the smallest earlier relative gain—exec—was not timed symmetrically in the new FUSE matrix. It treats the recorded ratios as results for that configuration, not generic FUSE performance. Its separate materialized-baseline concern distinguishes a valid narrow per-lookup comparison from the unmeasured preparation/switch work invoked by the broader motivation. These are retained review findings, not newly run comparison arms. A matched full lifecycle may legitimately differ from a hot lookup interval; neither should be reported as the other, and omitted measurements remain missing.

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
