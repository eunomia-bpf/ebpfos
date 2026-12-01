# Loading a component before the scheduler

**Question.** Can the existing verifier and JIT admit and execute a helper-free
component in Linux's initial boot task, before the scheduler and RCU are
initialized? Which early native service first prevents it?

**Setup.** A native built-in carrier calls `bpf_prog_alloc()` and `bpf_check()`
on Clang's exact socket-program instruction section, then invokes
`bpf_prog_run()`. The good component returns 74565 in two instructions; a
three-instruction scalar-pointer load is the rejection control. There are no
helpers, maps, BTF references or program file descriptors. The first four KVM
boots select a call immediately after `mm_core_init()`, `poking_init()`,
`sched_init()` or `rcu_init()`. Follow-up controls bracket `timekeeping_init()`
and call immediately after IRQ enable. An early serial console retains
failures before normal console initialization. A print-only observer exposes
the existing
verifier formatter's diagnostics; analyses, budgets and JIT algorithms are
unchanged. References remain held until a late initcall: dropping one with IRQs
disabled queues work in this Linux source. The late record counts reference
puts, not completed reclamations.

The base kernel is `286c34d8b17eef102e5e6f235f85dc34032fb309`.
Clang/LLD 18.1.3 build both the native fixture and the tiny BPF objects; QEMU
8.2.2 runs with KVM, host CPU, four vCPUs and 512 MiB. The inherited native
configuration has `CPU_MITIGATIONS=n`, `X86_KERNEL_IBT=y`, SMP and the always-on
BPF JIT. This fixture disables project runtime/KOperation options, full Clang
LTO and debug information/BTF. The build uses a small source overlay with
symlinks; the fixture does not edit the shared kernel submodule, and its image
is read in place. The first build began with a clean base checkout. During a
follow-up, live edits in another workstream exposed a compiler-input race; the final
retry snapshots the seven observed mutable BPF source/header files from the
base commit, retaining their directory layout. Other native source stays
linked in place; this is not a claim that all build inputs were frozen.

**Result.** Seven actual KVM boots locate the working boundary:

| Call site | IRQs disabled | Measured outcome |
|---|---:|---|
| After memory / poking / scheduler / RCU initialization (four boots) | 1 | Program allocation succeeds; `bpf_check()` faults in `ktime_get()`. |
| Immediately before `timekeeping_init()` | 1 | Same clock fault, on the same image as the working controls. |
| Immediately after `timekeeping_init()`, before `time_init()` | 1 | Constant returns 74565; two instructions, 27 JIT bytes. Invalid-pointer control returns EACCES (-13). |
| Immediately after IRQ enable | 0 | Same admission, return value and rejection. |

All entries have PID 0, one online CPU, slab available, preemption count 1 and
allocation mask 33551167. Both working entries preserve IRQ state and
preemption count, and finish boot to BusyBox. Each program's analysis processes
two instructions under the unchanged 1,000,000 limit. The late initcall drops
both references in PID 1 with four online CPUs and IRQs enabled. The five
failed boots panic at `ktime_get+0x88/0xd0`, address zero, through
`bpf_check+0x3a/0x1690`; none reaches analysis, JIT publication, component
execution or the bad-pointer control.

**What it teaches.** `bpf_check()` unconditionally reads `ktime_get_ns()` at
entry. Initialized timekeeping, rather than IRQ enable, is the measured
prerequisite here. The initial text-patching hypothesis was never reached.
See [the clock lesson](../../../../../archive/lessons/bootstrap-verifier-clock-dependency.md)
and [the source-overlay recurrence](../../../../../docs/dev/lessons/frozen-compiler-header-layout.md).
This is a bounded native-loader experiment. It does not
compile the verifier/JIT to eBPF, find an earliest point across configurations,
measure early-boot latency, or establish prerequisites for helpers, BTF,
ordinary descriptor publication or synchronous teardown. The observed Linux
boot boundary does not prove every preceding Linux initialization call is
mandatory in a smaller loader.

**Raw and key data.** [key-data.csv](key-data.csv) contains the boot records,
verifier work, failures and host-build verdicts. Each created run is accounted
for here:

| Raw directory | Analysis |
|---|---|
| `results/px3-bootstrap-before-scheduler-20261010-01/` | Host build fails: the carrier declaration appeared below `start_kernel()`, so the early calls had no visible declaration. No KVM execution. |
| `results/px3-bootstrap-before-scheduler-20261010-02/` | Host build fails: the moved declaration preceded headers defining `__init`. No KVM execution. |
| `results/px3-bootstrap-before-scheduler-20261010-03/` | Modified-file compilation fails: carrier omitted the header defining `BPF_LOG_LEVEL1`. No KVM execution. |
| `results/px3-bootstrap-before-scheduler-20261010-04/` | Native image `7.1.8-px3-boot-early #1`; four actual KVM boots after memory/poking/scheduler/RCU setup all fault at the initial verifier clock read. No program executes. |
| `results/px3-bootstrap-before-scheduler-20261010-05/` | Follow-up native build fails in `kernel/sysctl.o`: malformed BPF header macro expansion, then Clang frontend abort (exit 134) during concurrent live-source edits. Compressed compiler reproducer retained; no KVM execution. |
| `results/px3-bootstrap-before-scheduler-20261010-06/` | Native image `7.1.8-px3-boot-early #2`; three actual KVM boots: before timekeeping faults, after timekeeping and after IRQ enable execute and finish boot. Includes small pinned source snapshots. |

Raw build logs, objects, instruction sections, disassemblies, configuration,
carrier source and overlay patches are compressed. Commands and outcomes are
small JSON files. Guest subdirectories retain compressed serial logs. Raw is
retained to compare early faults with working controls and reproduce the
compiler-input failure; no whole-image BPF batch was run.

Reproduce with `python3 experiments/proto/archive/native-abi/bootstrap-before-scheduler/run.py
--out results/<new-run>` and, if needed, `--config <native-fixture-config>`.
The recorded retries reused only this prototype's own native build scratch via
`--reuse-build .build/px3-bootstrap-before-scheduler-20261010-01`.
