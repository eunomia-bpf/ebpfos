# Zero BPF stack storage still produced a machine frame

BPF stack-storage metadata does not account for all machine frame traffic. A stackless BPF body can still execute a frame prologue and epilogue on every call.

## What happened

On 2026-10-10 [30453f15](https://github.com/eunomia-bpf/ebpfos/commit/30453f15) loaded three controls on canonical stock `2d3e88d9f`, one-vCPU KVM, Clang 18.1.3, BPF v3 O2. Exported JIT bytes showed `push rbp; mov rsp,rbp` and `leave; ret` in every function despite zero BPF stack storage. Leaf and dispatcher each occupied 27 bytes, including hardening/NOPs. Adding the dispatcher cost a paired median 6.025 hardware cycles per iteration over 101 rounds of 4,096 calls; all 303 batch sums matched the arithmetic oracle. See [the report](../experiments/proto/archive/performance/jit-call-frames/README.md), `results/proto-jit-call-frames-20261010/`. Entry RBX/R13 saves occurred once per batch, not on each callee invocation.

## Root cause

The configured stock x86 JIT emits frame setup independently of local BPF storage. Source stack reports and machine call traffic therefore measure different quantities.

## Options and trade-offs

Direct calls keep small shared code but retain the actual JIT boundary. Inlining removes it with code-size and allocation trade-offs. Removing stock prologues in a private JIT is excluded; per-instruction attribution would need additional controls. P6 comparisons must inspect the loaded path, preserve P4 behavior and keep stock verification/JIT identities. These bounded samples supply no universal call price or component-performance result.

## Decision and rule location

[Design Performance](../../docs/design.md) owns direct calls, inlining and measured cost; [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids a project JIT and owns honest scope.

## Notice it early

Export loaded JIT function starts/lengths, then distinguish per-entry saves from per-call work. Do not equate zero reported BPF stack bytes with a frameless machine function.

## Related lessons

[px2 native tailcall comparison](px2-native-tailcall-comparison.md), [px2 call live value spills](px2-call-live-value-spills.md), [jit return thunk closure](jit-return-thunk-closure.md).
