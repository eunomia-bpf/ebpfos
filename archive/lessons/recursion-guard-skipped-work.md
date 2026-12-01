# A recursion guard protected storage by skipping nested work

A trace entry can protect a per-program private frame by refusing nested
execution. Preserved values then coexist with lost calls; adopting that
entry for required kernel work needs a source-defined delivery protocol.

## What happened

On 2026-10-10
[c5596337](https://github.com/eunomia-bpf/ebpfos/commit/c5596337)
measured one stock-admitted program attached to both task and timer raw
tracepoints. Of 2,176 hard-timer attempts, only 17 executed the program;
its stock `recursion_misses` rose by 2,159. All reported value errors were
zero, and interrupted JIT loop offsets witnessed 2,121 real overlaps while
task storage was live. Distinct admitted instances delivered all 2,058
timer attempts with no errors/misses and 2,026 measured loop overlaps.
Each case made 100,000 task attempts.

The [prototype report](../../experiments/proto/archive/native-abi/private-stack-entry/analysis.md)
identifies Clang 18.1.3/BPF v3 and Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63's stock verifier/JIT in four-vCPU KVM,
with both carriers pinned to CPU 0. Raw compressed logs, JIT/IP records,
commands and summary are in `results/px3-private-stack-entry-20261010-04/`.
No product entry was implemented or kernel admission budget changed.

## Root cause

The stock raw-tracepoint entry obtains the program's recursion context and
counts a miss rather than entering an already active same-CPU program.
This protects the measured private frame. Inference for the end-state
kernel: a guard that skips an operation cannot by itself preserve Linux's
required interrupt work. The prototype tests call delivery and storage,
not the source's complete interrupt semantics.

## Options and trade-offs

Retaining the guard fits this stock entry's admission contract and bounds
nested storage cost. A source-defined deferred/coalesced-work protocol could
be valid where Linux already provides one, but requires proof of request
retention, context and ordering; it was not tested here. Distinct instances
preserved the finite nesting at additional code/map/private-storage cost,
not as a general recursion solution. Ordinary call-local frames have their
own stock limits and runtime costs. Removing the guard aliased values in
the negative control and is not a valid remedy. [Design P4/P7/P8](../../docs/design.md)
requires faithful work delivery at actual OS entries, with compiled code
and single-instruction KOperations rather than a native dispatcher substitute.

## Decision and rule location

[Design Execution, context typing and source equality](../../docs/design.md) own
this requirement. The guarded trace route remains a diagnostic with honest
miss counts; it is not promoted to a correct OS entry. NMI, arbitrary
callbacks and cross-CPU delivery remain unmeasured. No new admission gate
or product policy is introduced.

## Notice it early

Count requested, attempted and actually executed calls independently of
successful value checks. Inspect recursion misses during real live-value
overlap. Before using a tracing entry for OS work, identify what source
protocol accounts for every skipped or deferred request.

## Related lessons

[Private-stack entry contract](private-stack-entry-guard.md),
[corrupted entry-kind accounting](entry-kind-spill-accounting.md),
[work enqueue versus source requests](delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request),
[rollback lost pending work](px1-rollback-pending-work.md),
[execution context](../../docs/dev/lessons/execution-context.md).

## Removable entry counters also skip observations, October 17

The [EV339-entry coverage run/CSVs](../../experiments/eval/coverage/linked-coverage-analysis.md)
records 147 compiled entries in fixed windows and 153 across all phases, with
213 observer recursion misses: 91 native and 122 compiled, all on three
already observed lock functions. A one-program-per-object counter and the
same successful attachment/watch order join each miss count to its function
and version without assuming sequential program IDs. Misses have no phase
breakdown; call counts are lower bounds and include measurement-induced
locking/background activity. The guard here belongs to removable tracing,
not the ordinary direct source binding: missing observations do not establish
lost kernel operations. It remains enabled; no verifier or entry rule is
weakened to improve a measurement count. Two KVM boots pass 64 fixed jobs and
678 entry observations. Raw: `results/ev-eval-20261017-38/`.
