# Saved task-register typing at real syscall entry

Question: which stock pointer types let a compiled syscall-entry component
read the saved task registers, and do those reads match the actual user entry?

Setup: separate native and compiled Linux KVM guests have four vCPUs; the
controller pins itself to CPU 0. Inline x86-64 SYSCALL enters `gettid` with
six distinct, varied 64-bit arguments. Assembly records the expected user
return IP, SP and flags immediately before entry. Each of 64 samples arms
one observation for that task. Native `sys_enter` reads the supplied `pt_regs`
and checks it equals `task_pt_regs(current)`. Two BPF components independently
read the same thirteen fields: six arguments, original syscall number, AX,
IP, SP, flags, CS and SS. Minimal CO-RE field declarations use the live image's
BTF without copying it. One raw tracepoint component obtains registers through
`bpf_get_current_task_btf` then `bpf_task_pt_regs`; a BTF tracepoint component
receives typed registers directly. Neither changes the saved frame.

Result: `results/px3-syscall-task-registers-20261010-01/` completes **192 actual
syscall-entry observations**—64 native and 64 through each BPF interface—with
zero argument, return-state, metadata or syscall-result errors. The helper reader matches the independently supplied entry-frame pointer;
the BTF reader uses that typed entry pointer directly. Its `same_frame` field
compares two reads of its own entry argument, not an independent task getter. Every sampled user CS/SS has
privilege level 3 and saved flags have IF set; IP/SP/flags exactly match the
assembly's expected values. `orig_ax=186`; saved AX is **-ENOSYS (-38)** at
entry, while the completed syscall returns the actual thread ID.

| Compiled interface | Verifier register type | BPF instructions | JIT bytes | Processed instructions |
|---|---|---:|---:|---:|
| Raw entry → typed current task → register helper | `trusted_ptr_task_struct` → `ptr_pt_regs` | 55 | 799 | 62 |
| BTF syscall entry | `trusted_ptr_pt_regs` | 51 | 260 | 55 |

Raw tracepoint arguments remain scalars even though their bits name the real
frame. Three load-only negative controls return **EACCES / -13**: casting raw
argument zero and reading rejects `R2 invalid mem access 'scalar'` (14 processed);
passing scalar `bpf_get_current_task` output to the register helper rejects its
pointer argument (15); writing through the helper's typed register pointer
rejects `only read is supported` (17). None is attached or executed. All stock
verifier limits remain unchanged, including the 1,000,000 instruction limit.

`results/px3-syscall-task-registers-20261010-02/` is a separate **load-only KVM
inspection**: the same five verdicts and two sizes recur; no entry samples are
executed. It saves exact public bytecode and JIT bytes. Both public dumps report
19 ordinary loads and zero probe-mode loads, but helper-based JIT text has
**13 unsigned address-range checks**, one before each register-field load;
the BTF-entry reader has zero. Stock dump code normalizes unsigned probe modes.
The JIT difference also includes the task/register acquisition instructions;
539 extra bytes are not an isolated price for the checks or a cycle result.

What it teaches: syscall entries need actual verifier pointer types. A C cast
of raw bits cannot supply them; a typed task helper supplies readable registers
with different trust and code generation from a typed entry. Values read out
of the frame, including user addresses, remain scalars. Reading the frame does
not grant register-write or user-memory authority. See the
[typing lesson](../../../../../archive/lessons/syscall-task-register-pointer-types.md)
and [public-dump lesson](../../../../../archive/lessons/translated-bytecode-load-modes.md).

Scope: x86-64, current-task `gettid` entry and resident register frames only.
This does not test remote tasks, register mutation, signal/ptrace changes,
exception or interrupt frames, entry/exit latency, fault recovery, early
hardware handoff or a compiled Linux syscall closure. The native fixture and
Linux syscall machinery remain native. Image read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0 / GNU ld 2.42, build #63,
2026-10-03 23:25:12 UTC. Clang 18.1.3 builds BPF (`-O2 -mcpu=v3`) and the
static C++ controller (`-mno-red-zone`); GCC 13.3.0 builds the module;
QEMU 8.2.2 uses KVM. This repository image retains stock checks and limits.
No product/kernel edits, custom verifier/JIT, canonical artifact copies or batch.

Raw: both named paths retain compressed build/console/kernel/verifier logs,
module, controller, BPF objects/IR/disassembly, native module disassembly and
commands. Run 02 also retains exported bytecode, exact JIT bytes and derived
JIT disassembly. This README analyzes both runs; neighboring
[measurements.csv](measurements.csv) preserves all 192 frames and expected
values, errors, admissions, sizes, verifier work, public load counts and JIT
check counts. Raw remains retained. Reproduce with
`python3 experiments/proto/archive/native-abi/syscall-task-registers/run.py --out results/<new-run>`;
add `--dump-only` for load-only inspection.
