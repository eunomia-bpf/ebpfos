# NMI entry context: measured result

The final four-vCPU KVM run executes the compiled body 256 times from actual
APIC NMIs, with 256 native calls as the separate body control. Every CPU/mode
cell requests and delivers 64 NMIs. All sixteen local words, interrupted PID,
CPU identity, context boundaries and execution counts match. There are zero
recursion misses. The final guest exits zero and unloads its test module.

The [29-row, 3,902-byte CSV](measurements.csv) covers every attempt below. Raw
remains compressed and untracked. These are scoped prototype measurements,
not WK admission gains or whole-kernel execution.

| Raw path | What ran and what it shows |
|---|---|
| `results/px3-nmi-context-contract-20261010-01/` | Runner ended during header preparation. No live runner or guest output remained when work resumed; termination cause unobserved. The empty build log, first command and incomplete build directory are retained. Four compressed files, 8,857 bytes. CSV records an incomplete-attempt error; no execution claim. |
| `results/px3-nmi-context-contract-20261011-02/` | Frozen-header module build rejects two densely written lines under GCC's `-Werror=misleading-indentation`. Splitting statements fixes the host build. Four compressed files, 15,158,863 bytes, including headers/source and diagnostic; no KVM run. |
| `results/px3-nmi-context-contract-20261011-03/` | Four-vCPU Linux guest delivers all 512 NMIs and executes 256 native / 256 compiled calls without body or context errors. Controller exits one because it incorrectly expected an empty sleepable raw program to fail loading. Actual load succeeds; non-sleepable user-copy load rejects. Seventeen compressed files, 17,565,805 bytes. This failed expectation is preserved rather than counted as a successful control. |
| `results/px3-nmi-context-contract-20261011-04/` | Corrected controller tests both loading and attachment. All 512 NMIs and 256 calls per body complete with zero checks; eligibility controls behave as below, guest exits zero, auditor passes. Eighteen compressed files, 17,566,243 bytes including audit. |

Each completed guest has `linux-console.log.gz` and `guest-logs.tar.gz`
containing controller output, verifier logs, CPU report and kernel log. Neither
completed guest reports a kernel BUG or WARNING. The out-of-tree module taints
the guest as expected. Build diagnostics, small source snapshots, module and
BPF objects, LLVM IR, disassembly, configuration and commands remain retained.

## Actual typing and entry eligibility

| Control | Load | Attach to tested NMI tracepoint | Execution |
|---|---|---|---|
| Non-sleepable compiled body | Admit: 243 translated instructions, 1,280 JIT bytes | Admit | 256 calls, zero errors |
| Empty `RAW_TRACEPOINT` with `BPF_F_SLEEPABLE` | Admit: two instructions | Reject, errno 22 (`EINVAL`) | Never executed |
| Non-sleepable raw program with `bpf_copy_from_user` | Reject, errno 22: `sleepable helper bpf_copy_from_user#148 in non-sleepable prog` | Not attempted | Never executed |

The positive verifier log gives `R0=trusted_ptr_task_struct()` after the current
task helper; the CO-RE PID read is at byte offset 1,520 in this image. It processes
368 instructions with an unchanged 1,000,000 limit. CPU/time helper results are
scalars. The source checks CPU less than four before accessing its statistics.
The sixteen-word source array occupies 128 bytes; compiler spills also use the
BPF frame. Its size is not an NMI entry-stack budget.

Frozen revision `b809cfaaf37b` explains the unexpected load result:
`can_be_sleepable()` in `kernel/bpf/verifier.c` permits raw tracepoints. At
attachment, `bpf_raw_tp_link_attach()` in `kernel/bpf/syscall.c` rejects a
sleepable program when `tracepoint_is_faultable()` is false. The test module's
ordinary `DECLARE_TRACE` supplies that non-faultable entry. Neither eligibility
control runs. No verifier rule, budget, JIT or entry guard was modified.

## Scope of the answer

The carrier serializes its test requests, pins the task by affinity and
preemption disable, holds RCU, disables IRQs, and checks handler state before
and after the body. NMI work does not acquire the carrier's held mutex. The
native and compiled bodies perform bounded local work, typed task reads and
ordinary non-sleeping helper calls. Statistics are owned by the test and read
after completion; this does not license writes to arbitrary kernel fields.
The approved typed-pointer-store extension is not exercised here.

Inference for the end state: memory typing and non-sleepable eligibility are
necessary but do not establish NMI safety for a closure. Its entry and callees
must preserve the source's interrupted lock, fault, RCU, CPU and reentrancy
constraints. [Earlier same-program overlap](../../../../../../experiments/proto/archive/native-abi/private-stack-nmi/analysis.md)
measured skipped work; this control deliberately has no outer BPF activation,
so it neither disproves nor fixes that limitation. NMI nesting, partial GS/root
entry, general lock progress and full compiled entry/return remain unproved.

Per-cell whole-window durations in the final run range from 1,669,490 to
1,804,800 ns native and 1,590,240 to 2,212,050 ns compiled for 64 requests.
Those windows include APIC delivery, waiting, entry and bookkeeping. Their
ranges overlap and do not isolate body or entry cost; no overhead or hardware
cycle claim follows.

## Machine and tools

Image read in place: `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`.
Guest reports Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP
PREEMPT_DYNAMIC, built 2026-10-03 23:25:12 UTC with GCC 13.3.0 and GNU ld 2.42.
The retained test image has existing experimental substrate; this body uses
ordinary raw-tracepoint verification/JIT and standard helpers, without a new
kernel service. Module headers are frozen at `b809cfaaf37b` rather than read
from the changing working source. BPF compilation uses Clang 18.1.3, `-O2 -g
-target bpf -mcpu=v3`; the controller uses Clang++ 18 and the existing static
libbpf C API archive. QEMU 8.2.2 runs with KVM, host CPU, four vCPUs, 512 MiB.
The guest reports AMD EPYC 7R12; host kernel is Linux 6.8.0-124-generic.
No canonical IR, BTF or image was copied; no whole-image batch ran.
