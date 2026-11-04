# Host benchmark overrides were not forwarded to guest Make

An orchestration variable set on the host does not automatically configure a new Make invocation inside a VM. The requested settings and executed guest settings can differ.

## What happened

The [June 15 latency-sampling implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-kvm-bench-latency-sampling.md) found the guest invocation previously passed only RUN_ID. It explicitly forwarded SAMPLES, BENCH_ITERS, BENCH_LATENCY_SAMPLES and BENCH_LATENCY_BATCH, and recorded the effective guest values in bench-start. The corrected `results/phase1/20260615T-kvm-bench-latency-pilot/bench.jsonl` contained 35 benchmark rows and 70 latency rows with latency_samples=2 and latency_batch=4. The report records the missing forwarding and repair, without naming a separately executed run where a particular override was lost.

## Root cause

The VM launch boundary created a separate command environment. Host Make’s variable setting was not itself an argument to guest Make; the report directly establishes the original command’s limited forwarding.

## Options and trade-offs

Passing the required knobs explicitly is inexpensive and makes the actual workload assessable. A shared declared configuration file is also viable but must be consumed by the guest. Copying all host environment variables introduces accidental dependencies; recording only requested values leaves the executed settings unknown. This orchestration repair changes neither Linux nor verifier semantics, but matching effective iterations and sampling units is necessary for interpretable performance.

## Decision and rule location

The historical launcher forwarded the benchmark knobs and the guest recorded its actual values. [Design Measurement](../../docs/design.md) owns comparable experiment conditions; [AGENTS.md Execution evidence](../../AGENTS.md) owns truthful execution claims.

## Notice it early

Inspect the child command at each process/container/VM boundary. Compare the effective settings in raw guest output with the requested host settings before comparing counts or timings.
