# The workload command used an unsupported argument format

Similar-looking command-line tools accept different option and list formats. A rejected invocation runs no workload and needs a command-contract correction before its outcome can be interpreted.

## What happened

The July 1 [TableFS report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-tablefs-fsbench-individual-workload-reproduction.md) discarded an invocation using `--configfile=<path>`: fsbench accepted only `-configfile <path>`. The July 2 [Clojure batch](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-swe-rebench-v2-hf-clojure-batch-reproduction.md) rejected several positional values following `--instance-ids`; a single comma-separated string ran three rows and passed the declared oracle, with one raw nested-Docker caveat. Raw roots: `results/reproduction/2026-07-01-official-workloads/tablefs-fsbench-individual/` and `results/reproduction/2026-07-02-official-workloads/swe-rebench-v2-hf-clojure-batch/`, including original/v2 evaluator logs and exit files.

The earlier [June 15 real-ccache report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w4-real-ccache-kvm-witness.md) found that installed ccache 4.9.1 did not support --format=json. The runner used --print-stats key/value output and parsed the required fields; `results/phase1/20260615T-parent-key-poc/w4-ccache-real-stats.txt` recorded two misses and two direct hits. The report describes a host capability check, not a separately archived failed workload attempt. The real KVM compile and later policy-content check remained separate stages; correcting statistics syntax did not establish that compilation itself used the policy.

The July 30 [mdtest implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-implementation.md) found mdtest 4.0.0 has no --version option. The host feasibility check used its fixed Git tag/commit rather than inventing a binary version command. The same source check found Ninja requires example/passthrough_ll although Meson names the example passthrough_ll. These repaired invocation contracts before any guest cell existed; no workload or verifier failure is credited from the rejected commands.

## Root cause

The invocations assumed GNU option spelling or multiple-value parsing that the actual programs did not implement. The reports directly identify the valid syntax; this differs from an upstream harness calling a retired command, covered by [CLI drift](stale-workload-cli-contract.md).

## Options and trade-offs

Reading the actual parser/help and correcting syntax is cheap and preserves the workload definition. Adding a wrapper can improve usability but introduces maintenance and a changed invocation surface. Treating parse failure as an application failure misstates which code ran. Argument correction supplies no Linux equivalence, stock admission or performance result; the valid run still needs its full oracle.

## Decision and rule location

Both argument formats were corrected and the original failures retained. [AGENTS.md Execution evidence](../../AGENTS.md) owns actual execution scope; [design Measurement](../design.md) owns the source workload.

## Notice it early

Check the actual option parser and whether a list is repeated, positional or comma-separated. Locate the first workload output after parsing before crediting an attempt.
