# Private BPF stacks depended on the real entry's recursion guard

Stock admission of a private-stack program relies on its actual entry
contract. Per-program, per-CPU storage is not a fresh invocation frame;
entering the same program through an invalid caller can alias live values
even though its bytecode was admitted unchanged.

## What happened

The [private-stack entry prototype](../../experiments/proto/archive/native-abi/private-stack-entry/analysis.md)
measured task-to-hardirq nesting in KVM on 2026-10-10. Its stock-admitted raw
tracepoint function used 99 instructions, 433 JIT bytes and a 128-byte frame:
64 bytes of source array plus compiler spills. Exact JIT text selects a
per-program, per-CPU frame through `r9` plus GS, without a new frame allocation
for each invocation. The scalar entry-kind spill is stored at `r9-80`.
[c5596337](https://github.com/eunomia-bpf/ebpfos/commit/c5596337)
records Clang 18.1.3/BPF v3 and stock verifier/JIT execution in Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0, four-vCPU KVM.
The task and hard timer ran on CPU 0 with the carrier's RCU/preemption protection.
Each instance processed 1,181 verifier instructions with unchanged budgets.

The same program attached to task and timer tracepoints preserved all outer
values but delivered only 17 of 2,176 timer attempts: the program's stock
`recursion_misses` counter rose by 2,159. Distinct instances delivered all
2,058 timer attempts with no value errors or misses. Interrupted instruction
pointers at loop offsets `0x98`/`0x9b` witnessed 2,121/2,026 real timer interruptions during task execution, respectively. These counts are narrower than all recorded text hits.

An intentionally incorrect native caller ran the admitted same program
without the raw-tracepoint guard. Its independent attempt counts disagree
with the component's classification, with 2,115 reported wrong values.
Inference from JIT spills and counts: nested frame aliasing changed the
saved entry kind and misclassified outer calls; the separate
[accounting lesson](entry-kind-spill-accounting.md) keeps that evidence and
its attribution limits. Run `-03` retains the failed initial assumption;
`results/px3-private-stack-entry-20261010-04/` retains corrected attribution,
compressed serial/verifier/kernel evidence, IR, disassembly and exact JIT/IP
records. No verifier, JIT or product entry changed; the bypass is invalid.

The native call-local control preserved values through 2,111 measured
live-loop interruptions in a separate guest. Initial build and log-capacity
failures remain under run `-01` and `-02`; neither is treated as execution.

## Root cause

Stock `__bpf_trace_run` obtains the program's recursion context before calling
it and increments misses when already active on that CPU. The exact JIT
storage selection and guarded/bypass controls support the need for that
contract. Admission did not authorize the deliberately different native
caller; this is an entry-ABI fact, not a verifier defect.

## Options and trade-offs

Keeping the stock guard preserves this storage contract and admitted code,
but its [skipped nested work](recursion-guard-skipped-work.md) needs separate
source-semantic analysis for OS entries. Distinct instances cost extra code,
maps and per-CPU storage and preserved this bounded nesting; they do not
solve arbitrary recursion. Normal call-stack storage preserves call-local
values with its own capacity and allocation costs, as the
[prior control](stack-barrier-nested-entry.md) shows. A general compiler
entry/storage protocol requires further work and stock acceptance in each
actual context under [Design P3/P4/P7](../../docs/design.md). Bypassing the guard
provides neither faithful execution nor a valid stock-entry alternative.

## Decision and rule location

NMI nesting, cross-CPU concurrency and arbitrary source callbacks remain
unmeasured. [Design Execution and context typing](../../docs/design.md) own the
entry contract; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest admission evidence.
This prototype diagnoses the specific entry/storage pair, without adding
a product rule or proving all private-stack program types safe.

## Notice it early

Read actual entry code and exact JIT frame selection together. Exercise
real overlap while values are live, inspect recursion misses alongside
attempt/delivery counts, and distinguish a valid nested entry from a
deliberately invalid caller. Include compiler spills in the live storage.

## Related lessons

[Skipped nested work](recursion-guard-skipped-work.md),
[entry-kind accounting](entry-kind-spill-accounting.md),
[call-local hard-entry storage](stack-barrier-nested-entry.md),
[private-stack eligibility](px2-private-stack-call-chains.md),
[log capacity](px2-verifier-log-capacity.md).
