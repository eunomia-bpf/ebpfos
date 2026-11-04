# Task stack and register handover

Question: can compiled preparation plus individual machine operations preserve
`switch_to`'s stack/register handover, what must the verifier know, and what does
that split cost?

Setup: a native Clang 18 C++ guest under real KVM alternates two suspended
stacks. A direct assembly baseline follows Linux's six-register inactive-frame
layout. The split path calls compiled `prepare_transfer(prev,next,live_frame)`
to store/load typed frame pointers, then performs the same machine stack and
register transfer. Each PUSH, POP, stack-register move and RET is visible as an
individual instruction; there is no project JIT or opaque switch KOperation.
A separate four-vCPU Linux KVM guest submits four diagnostic programs to its
unchanged verifier/JIT, without executing them.

Result: 2,048 checked handovers pass all six preserved registers, live local
words and pointers into those locals, previous-task return values, stack bounds
and IF=0. Another 880,000 handovers are timed, with 88,000 warmup handovers
excluded. Median virtual TSC ticks per handover are 28.361 direct and 28.490
split; paired extra median 0.052, range -1.901 to 1.818. This run does not resolve
an added cost. Neither path is eBPF, and these are not core-cycle counts.

Stock verifier: local-frame access admits; assigning R10 rejects even with the
same frame pointer. A trusted current-task pointer permits reading the actual
`thread.sp` at byte offset 3104, but yields a scalar; dereferencing it rejects.
Two programs admit, two reject. No suspended eBPF task is admitted or executed.

What it teaches: typed field access is only part of the handover contract.
The source stack's lifetime, initialized suspended frame, saved-register types,
return point and exclusive task ownership must survive suspension. An ordinary
BPF call and its fixed frame do not yet represent that transfer. The approved
typed-store rule adds memory checks, not permission to change continuation state.
The next coordinator questions are page-table updates, NMI context and typed
per-CPU base; the remaining XSAVE/XRSTOR series is left unrun.

[Analysis](analysis.md), [CSV](measurements.csv) (34 rows, 4,226 bytes) and
[lesson](../../../../../archive/lessons/task-switch-suspended-frame-proof.md) retain the
measurement. Raw: `results/px3-task-switch-handover-20261010-01/` (host IR
command failure) and `results/px3-task-switch-handover-20261010-02/` (both KVM
controls). Raw is compressed and retained; images are read in place.

```sh
python3 experiments/proto/archive/native-abi/task-switch-handover/run.py --out results/<new-run>
python3 experiments/proto/archive/native-abi/task-switch-handover/analyze.py --out results/<new-run>
```

The native handover is the isolated stack/register portion, not Linux's full
scheduler, `__switch_to`, address-space switch, GS/FPU/TSS update, stack-canary
update or RSB hardening. No interrupts, NMI, SMP scheduling or replacement ran
on those stacks. The existing test kernel remains the verifier oracle.
