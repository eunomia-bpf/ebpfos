# Stock JIT direct-call frames

**Question.** What stack adjustments and register saves does the stock x86
BPF JIT emit around tiny direct calls, and what does another dispatcher cost?

**Setup.** One real KVM guest, one vCPU, `-cpu host`, canonical stock Linux
image `/workspaces/canonical/20261006-2d3e88d9f/image.bzImage` (source
`2d3e88d9f`, guest reports 7.1.8). Clang 18.1.3, BPF v3, `-O2`; canonical
libbpf static library. Three raw system-call tracepoint programs read the same
volatile byte array and sum 4,096 XOR results: inline arithmetic, a direct
leaf call, and a dispatcher that calls that leaf. No BPF stack storage is
used. Every byte input appears 16 times per batch; all 303 timed batch sums
match the native C++ oracle, 522,240.

The harness rotates program order over 101 rounds, warms each entry, and
subtracts an unattached `getpid` measurement from hardware CPU-cycle counts
(task user/kernel execution, hypervisor excluded). Differences between entries
are paired within each round. It exports the actual loaded JIT bytes, function
addresses and lengths through `bpf_prog_info`; host disassembly reads those
bytes without changing or executing them. Virtual TSC ticks remain separate.

**Result (2026-10-10).**

| Body | Cycles per iteration | Translated 8-byte slots | JIT bytes, by function |
|---|---:|---:|---|
| Inline XOR | 4.521 | 20 | entry 98 |
| Entry → leaf | 8.529 | 24 | entry 111; leaf 27 |
| Entry → dispatcher → leaf | 14.572 | 26 | entry 111; dispatcher 27; leaf 27 |

The paired extra cost was **4.005 cycles** for the first call (middle half
3.884–4.192) and **6.025 cycles** for the added dispatcher (5.857–6.181).
All three programs loaded with the unchanged stock verifier.

Every JIT function pushes `%rbp`, establishes a frame pointer, and ends with
`leave; ret`, despite using no BPF stack storage. Neither callee saves other
registers or reserves local stack bytes. The call-containing entries save
`%rbx` and `%r13` once per batch for the loop's sum and index; the inline entry
does not. The 27-byte callees also contain two `endbr64` instructions and
eight bytes of NOPs before their body. Calls target the exported start address.

**What it teaches.** Zero BPF stack storage does not mean a frameless machine
function. Per-entry saves are amortized across the batch, while each dispatcher
executes its own prologue and epilogue on every iteration. The first-call
comparison also changes loop register allocation and return-value handling;
the added dispatcher keeps the entry loop structure. These measurements do
not isolate the cost of individual frame or hardening instructions, establish
a universal call price, or measure a whole kernel component.

**Raw path.** `results/proto-jit-call-frames-20261010/`: compressed KVM serial
and output archive, 303 timing samples, result JSON, compiler commands, input
BPF object, harness binary, exact translated/JIT bytes and disassembly, and
stock JIT source excerpts (about 1.8 MiB). Canonical inputs stay in place.

```sh
python3 archive/experiments/proto/archive/performance/jit-call-frames/run.py --out results/proto-jit-call-frames-NEW
```

Next question: how much do live values exceeding BPF's four preserved
registers add in spills, stack storage and cycles across a call?
