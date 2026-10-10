# The upstream reference solution failed its own workload tests

A supplied reference solution is an input to a correctness experiment, not evidence that the experiment passed. Its output can be incomplete even through the official harness.

## What happened

The July 1 [forensics suite](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-terminal-bench-forensics-document-suite-reproduction.md) ran the unmodified oracle agent: `password-recovery` passed 0/2 checks because `/app/recovered_passwords.txt` was absent; seven other tasks passed. Raw: `results/reproduction/2026-07-01-official-workloads/terminal-bench-forensics-document-oracle-suite/`, including the dated `results.json`, run log and task sessions. This was a workload-level failure, rather than a claim about model-solving accuracy.

## Root cause

The expected output file was not created. The report does not diagnose why the reference recovery commands failed; assuming the gold solution was correct would bypass the actual oracle.

## Options and trade-offs

Preserving the failed official run costs no semantic fidelity. Debugging and repairing the reference solution may produce a useful adapted workload but needs a new result and a labeled change. Selecting another self-contained passing workload reduces effort while narrowing scope. A gold label proves neither faithful Linux behavior nor stock BPF admission; performance requires an actual correctness pass.

## Decision and rule location

The task stayed unresolved and was not credited as a passing reproduction. [AGENTS.md Execution evidence](../../AGENTS.md) owns raw failures; [design Measurement](../design.md) owns source-level correctness.

## Notice it early

Run the reference through the same assertions before using it as a baseline. Check required outputs and per-task verdicts, even when a harness calls the input oracle or gold.
