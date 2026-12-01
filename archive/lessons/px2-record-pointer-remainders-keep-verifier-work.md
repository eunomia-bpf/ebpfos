# Record-pointer remainder bounds retained the same verifier work

An admitted visit bound does not necessarily add visible verifier work for
each new remainder visit. Extrapolating from one bound can confuse the
possible number of full groups with the residual visits.

## What happened

On 2026-10-10, [9800e8ff](https://github.com/eunomia-bpf/ebpfos/commit/9800e8ff82c9422119319085904ee21d613521df)
published the [remainder-bound prototype](../experiments/proto/archive/loops/bpf-loop-record-pointer-remainder-boundary/README.md), which
filled the missing bounds 33–35 in the preceding nonnull global record-pointer
loop experiment. Stock Linux 7.1.8 #10 in one-vCPU KVM admitted every pointer
entry at 576,971 processed instructions and every scalar-index control at
6,283. All 3,360 BPF and 3,360 native cases matched the bounded oracle.
Raw is compressed under
`results/proto-bpf-loop-record-pointer-remainder-boundary-20261010/`; report
and adjacent CSV retain complete verdicts, code/BTF and bounded checks.

## Root cause

Together with the prior bound-32/36 run, this measures admission at 32, 33, 34
and 35, followed by caller work exhaustion at 36. Aggregate work and all three
state counters are identical at 32–35 within either interface. These bounds
permit eight full four-visit groups, with maximum remainder zero through
three; 36 permits nine full groups. The work jump coincides with the larger
group count. This is an observation about this compiled fixture, not a proof
of pruning behavior or general monotonicity. Successful logs retain aggregate
statistics, not a detailed successful trace or per-function work count.

Only guard immediate bytes 76 and 84 differ within an interface, with equal
relocation tuples. Pointer and index interfaces differ in address formation
and machine code, so the 570,688-instruction completed-work difference does
not isolate argument-type checking. Pointer frames are smaller, but caller
work and entry/JIT sizes are larger. No cycles, re-entry cost, Linux lowering
or WK admission gain was measured. Final bounded snapshots establish no
intermediate-write, fault or concurrent equivalence proof.

## Options and trade-offs

A loop's admitted visit bound need not charge a separately visible increment
for each additional remainder. Measure adjacent group boundaries before
extrapolating from a single accepted bound. Here the measured transition is
35/36; scalar addressing still costs much less verification work.

Keeping this grouped pointer form retains the tested operations but limits
admissible full groups. Scalar addressing has much lower completed work here
and a larger caller frame; source-equivalent interface lowering costs analysis.
Changing group width or outlining may trade code size, context precision and
repeated verifier work, requiring a separate control. Unchanged aggregate
counters do not justify dropping visits or rewriting bytecode. P2–P4/P6 in
[design](../../docs/design.md) keeps source behavior, stock limits and measured costs.

The adjacent-table postprocessor also failed by mixing a relative new run
path with an absolute repository path. Resolving the run path before taking
its repository-relative name repaired the host table; both the failed source
and reproduced diagnostic remain compressed. No guest result changed. This
is the same path-base issue described in
[relative artifact paths](workload-artifact-path-bases.md), now at report joining.

## Decision and rule location

Faithful compilation and stock semantics stay in [design](../../docs/design.md) and
[CONTRIBUTING.md](../../CONTRIBUTING.md).
The prototype records the measured 35/36 transition without introducing a
compiler rule or claiming a pruning explanation.

## Notice it early

Probe every missing bound around a group boundary with matching code/BTF and
separate accepted/failed work counters. Preserve success-log scope. Normalize
host report paths against one repository base before joining prior measurements.

## Related lessons

[The previous eight/nine-group bracket](px2-nonnull-record-loop-admits-eight-groups.md),
[nonnull did not reduce bound-40 work](px2-nonnull-contract-does-not-reduce-caller-work.md),
[isolated nonnull callee read](px2-global-record-pointer-needs-nonnull-contract.md).
