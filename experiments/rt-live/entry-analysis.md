# Linked scheduler entries under BusyBox, 2026-10-15

**Functions active together: 87.** One complete 135-original scheduler object
loads in non-sleepable replacement context. Two resident copies supply the
same 87 real Linux entries through one group journal. Six distinct compiled
functions are observed executing in each version under a continuous BusyBox
workload. This count excludes the load root, support globals, observers and
unpublished preparation probes.

All 263 distinct shared pure-function input cases match separate native Linux:
262 scalar PELT cases and one empty observable result for the void/no-memory
idle hook. There are 296 comparisons when the two compiled versions are counted
separately, with zero failures among these two checked functions. The other
85 active functions do **not** have a function-level differential result.
Workload success is not substituted for those missing checks.

Raw evidence is `results/rt-scheduler-switch-20261015-05/`. Final arms are
`entry-kvm-04-native/`, `entry-kvm-04-compiled/` and `entry-kvm-04-failure/`.
[Counts](../../archive/experiments/rt-live/entry-data/counts.csv), [all 135 entry verdicts](../../archive/experiments/rt-live/entry-data/bindings.csv),
[per-call distributions](../../archive/experiments/rt-live/entry-data/per-call.csv),
[differential coverage](../../archive/experiments/rt-live/entry-data/differential.csv),
[every shared case](../../archive/experiments/rt-live/entry-data/differential-cases.csv),
[publication/rollback journal](../../archive/experiments/rt-live/entry-data/journal.csv),
[actual entry bytes](../../archive/experiments/rt-live/entry-data/entry-code.csv),
[complete admissions](../../archive/experiments/rt-live/entry-data/admission.csv),
[workloads](../../archive/experiments/rt-live/entry-data/workloads.csv) and [binary identities](../../archive/experiments/rt-live/entry-data/identity.csv)
are committed. Regenerate with:

```
python3 experiments/rt-live/entry_extract.py \
  --raw results/rt-scheduler-switch-20261015-05 \
  --out archive/experiments/rt-live/entry-data
```

## One linked component and one publication journal

The existing LLVM static link retains all 135 originals and 17 support bodies.
All 135 originals and 14 global support bodies independently check in each
complete KVM load, at 15,517 processed instructions under the unchanged
1,000,000 limit. The compiler input contains 842 source-write declarations.
The [compiler-frontier follow-up](frontier-analysis.md) identifies an older
linked libbpf that does not forward that extension; the earlier assertion that
all 842 reach the verifier is withdrawn. Admission/execution observations
remain separate from authority-table transport. U's
lowering binds real Linux globals and per-CPU objects; mutable Linux state is
not copied into private maps. Source bodies and guards remain unchanged.

The first non-sleepable load stopped at existing terminal UD2 registration.
Kernel `d930416c7` admits the existing instruction contracts for explicitly
marked non-sleepable replacement components. Proofs, payloads, prototypes and
budgets remain unchanged; no new KOperation is added. The earlier syscall
registration is retained.

The read-only LLVM/native-BTF audit finds 120 register-compatible originals.
ELF's retained mcount sites identify 111 live entry candidates. The kernel's
cold prototype contract accepts 87 and refuses 24; no refusal is overridden.
The remaining 24 originals comprise 15 register-ABI refusals, five missing
trace sites and four functions in freed initialization text. Every function's
status is in the entry table.

Kernel `1eb1a91b7` resolves native entries and verified global JIT addresses
once, retains both complete parents and prepares standard direct-ftrace hashes.
One file descriptor owns the entire set and its inverse. The compiled C/eBPF
manager publishes, switches, cancels and closes that set. There are no
per-function adapters or hand-maintained function lists. Cold preparation
probes do not publish any entry; all 87 install in one batch per transition.
The optional native-entry plan now runs directly from `component.py`'s WK
manifest. Repeating that pipeline reproduces the exact executed ELF, complete
write table and entry plan.

Publication uses Linux's stock batch direct-ftrace add/modify/delete APIs and
x86 breakpoint-safe text synchronization. One following `stop_machine`
rendezvous completes publication. CPUs are not held stopped throughout the
text update: the stock updater needs its cross-CPU rendezvous to run. This is
not an all-task stack drain or simultaneous instruction-store atomicity to
NMIs. Layouts are unchanged, and published old graphs retain references while
suspended frames might exist. Physical reclamation remains open.

After observer removal, all 174 native-entry reads across the two versions
are `JMP rel32` instructions to the actual corresponding JIT addresses. All
174 JIT prefix reads show ENDBR followed by the original NOP patch area,
without an observer trampoline. The ordinary route adds one direct jump;
there is no activation lock, atomic, lookup, ticket or counter per source call.
The normal BPF JIT prologue remains. Kernel `85629d722` restricts building this
substrate to the tested x86-64/direct-ftrace/jump-entry configuration without
CFI; other signature-prefix contracts are not bypassed.

The executed image SHA-256 is
`e45dc6e9efbc219b5afebaa2833529ceecb3cbd7ad03b4b257ddfdc0fbc57397`;
the component is
`799d64bbf8a3188325fd2769d0ffa839dff9f6b53be63f4efc4c8ff914c04bf5`.
The image contains the exact direct-entry C source later committed as
`1eb1a91b7`; subsequent Makefile eligibility changes do not change executable
code in this enabled configuration. Frozen sources, binaries and compiler
receipts are retained. Clang/LLVM 18 and matching frozen kernel/libbpf headers
are identified in `entry-inputs/context.json.gz`.

## Actual callers, cost and differential scope

Each arm uses four KVM CPUs and 2 GB RAM. Native Linux runs separately with
source entries untouched. BusyBox continuously performs file, directory,
symlink, signal, fork/wait and arithmetic work across the switches. Both normal
arms finish 54 complete workload blocks with identical block contents. A
userspace driver also invokes the real scheduler interval syscall; it never
calls a private source-function test entry. Both source-object userspace handles
close after publication; the journal keeps the graphs alive through later
switches and rollback.

The same removable fentry/fexit programs measure both arms with
`bpf_ktime_get_ns`; actual before/after clocksource readbacks are `tsc` in every
guest. These are **TSC-backed observer spans**, including observation effects,
not an isolated price for the direct jump. Calls interrupted by task switches
or migration are excluded and counted. Unmatched events and sample-cap
omissions are reported. Native sampling has 81 unmatched events and one
context-switch exclusion; compiled sampling has neither. There are 42,383
native and 40,396 compiled timing samples.

| Function | Native median / p99 ns | Version 1 median / p99 ns | Version 2 median / p99 ns |
|---|---:|---:|---:|
| `__accumulate_pelt_segments` | 40 / 610 | 50 / 601 | 50 / 250 |
| `arch_cpu_idle_exit` | 70 / 340 | 120 / 660 | 110 / 650 |
| `avg_vruntime` | 60 / 530 | 60 / 730 | 60 / 590 |
| `calc_global_load` | 210 / 430 | 260 / 330 | 260 / 400 |
| `cputime_adjust` | 70 / 240 | 100 / 310 | 80 / 330 |
| `vruntime_eligible` | 70 / 610 | 110 / 910 | 80 / 920 |

The CSV reports every original, including empty timing cells for entries not
observed. Unpaired input distributions do not establish a causal activation
cost. For PELT's shared scalar inputs, the native and compiled captured-call
medians are both 30 ns in each version; single-call clocks are coarse. The
void hook's differential checks an empty observable result, not arbitrary
kernel effects. Neither result proves equal performance for other functions.

The LLVM audit automatically classifies scalar/void return checks from memory
effects and native prototypes. Observers capture actual argument/return tuples
only for those cases; integer widths are normalized through native BTF.
All 8,340 native and 16,458 compiled scalar records are retained, with no record
omissions. Only shared inputs are compared; unmatched inputs are counted.
Stateful effects, pointer graphs and unexecuted functions remain unchecked.

## Whole-set recovery and retained failures

The normal arm exercises native→version 1→version 2, cancellation to native,
reactivation and rollback. A stale source version returns `ESTALE` and leaves
version 1 active. After observers detach, both versions install again for
entry/JIT-byte inspection and then return to native.

The failure arm terminates BusyBox while version 2 is installed. The driver
detects the failed workload, asks the compiled manager to cancel, and all 87
entries return to native through the same journal before close. Its nonzero
exit is intentional. Completed Linux work and scheduling state remain in place;
rollback restores bindings, not historical runqueue values. No guest has an
Oops or kernel panic.

Earlier diagnostic attempts remain raw. The discarded pointer-formal rewrite
and old UD2 refusal are in the [preflight analysis](native-context-analysis.md).
A call-cell draft prepared only 12 of 20 candidates and published none; the
real-entry framework supersedes it. A shortened native-archive member path
matched two objects; original absolute member paths fix that build stop.
The first per-CPU timer mismatched preempted tasks and produced impossible
idle spans; its costs are withdrawn. Task/context keys and switch epochs
repair pairing. A later reader required epoll, absent in this guest, and
retained observer objects exhausted file descriptors. Ordinary BPF hash records
and link-owned programs fix both without changing source admission limits.
Five Makefile configuration controls also pass.

The next generic work is handling the 24 cold ABI-contract refusals and
extending the oracle to stateful effects. Function-pointer member prototypes
and scalar-array views currently refuse rather than receiving exceptions.
The 15 register ABIs, missing trace sites, initialization-time activation and
physical retirement remain explicit limits. No per-function workaround is
introduced to increase the count.
