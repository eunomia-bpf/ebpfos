# Compiled work in NMI context

**Question.** What can a small compiled function do during a real NMI, and which
context facts does admission need?

**Setup.** A test-only module sends 64 CPU-addressed APIC NMIs per mode on each
of four KVM vCPUs. The handler runs either a native body or an ordinary
raw-tracepoint BPF body. Both check sixteen volatile local words, read the
interrupted task's PID, CPU and time, and record completion. The compiled body
obtains a trusted BTF task pointer from `bpf_get_current_task_btf`. The carrier
checks actual NMI context, disabled IRQs and unchanged preemption/RCU state.
No task-side instance of that BPF program is active during interruption.
Two eligibility controls are never executed.

**Result.** The final run delivered 512 NMIs: 256 native and 256 compiled calls,
with zero value, CPU, PID, context, timeout or recursion-miss errors. The
compiled program has 243 translated instructions and 1,280 JIT bytes. An empty
sleepable raw-tracepoint program loads but cannot attach to this non-faultable
tracepoint (`EINVAL`). A non-sleepable program calling `bpf_copy_from_user`
rejects at load. The earlier mistaken expectation that the sleepable program
would reject at load is retained, alongside its successful body measurements.

**What it teaches.** Program flags and helper eligibility are checked separately
from the actual entry. A trusted task pointer proves the tested memory access;
it does not prove arbitrary callees safe in NMI context. The compiled entry
needs source facts for non-sleeping work, interrupted lock ownership, storage
reentrancy, CPU stability and permitted fault/RCU behavior. The stock entry and
storage guards remain in place. This is one bounded function, not a general
NMI safety proof or a compiled NMI entry/return implementation.

**Evidence.** [Analysis](analysis.md), [key CSV](measurements.csv), and the
updated [execution-context lesson](../../../../../../docs/dev/lessons/execution-context.md).
Raw directories: `results/px3-nmi-context-contract-20261010-01/` and
`results/px3-nmi-context-contract-20261011-{02,03,04}/`, compressed and retained.
The image is Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63; Clang 18.1.3,
GCC 13.3.0, QEMU 8.2.2. No image copy or whole-image run.

Reproduce from the repository root with a fresh raw directory:

```sh
python3 archive/experiments/proto/archive/native-abi/nmi-context-contract/run.py --out results/<fresh-run>
python3 archive/experiments/proto/archive/native-abi/nmi-context-contract/analyze.py --out results/<fresh-run>
```
