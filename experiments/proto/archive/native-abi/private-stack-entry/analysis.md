# Private stacks and nested entry

Question: does a stock BPF private stack preserve live values when the same
compiled function is entered from both a task and a hard timer interrupt?

Setup: a raw-tracepoint component initializes eight 64-bit stack cells,
performs 256 locked OR-by-zero operations, checks the cells and counts calls
by entry kind. Compiler spills expand the 64-byte array to a 128-byte BPF frame.
The unchanged x86 JIT selects a per-program, per-CPU private frame through
`r9` plus GS; the entry-kind spill resides at `r9-80`. Two module tracepoints
supply scalar seed/kind arguments through the stock raw-tracepoint path.
Separate native/compiled KVM guests have four vCPUs; the task and 100-us hard
hrtimer are pinned to CPU 0. Each case makes 100,000 task attempts. Interrupted
IPs locate real overlap. The task carrier supplies RCU/preemption protection.

Result, 2026-10-10: two independently loaded instances each admit at 99 BPF
instructions/433 JIT bytes, processing 1,181 verifier instructions with
unchanged limits.

| Entry case | Timer attempts | Reported timer calls | Recursion misses | Reported task calls |
|---|---:|---:|---:|---:|
| Native call-local stack | 2,124 | 2,124 | 0 | 100,000 |
| Same program at both tracepoints | 2,176 | 17 | 2,159 | 100,000 |
| Distinct program instances | 2,058 | 2,058 | 0 | 100,000 |
| Deliberate guard bypass | 2,119 | 4,234 | 0 | 97,885 |

Valid cases report zero wrong values and preserve IRQ/RCU/preemption state.
The same/distinct/bypass cases witness 2,121/2,026/2,109 interruptions at JIT
loop offsets `0x98`/`0x9b`, with private storage live. Native loop labels
witness 2,111. The bypass is an intentionally incorrect native caller confined
to scalar scratch in this guest: private-frame aliasing changes the spilled
entry kind, misclassifying 2,115 outer calls and reporting 2,115 value errors
in the timer bucket. Those are not 2,115 actual timer failures.

What it teaches: private-stack admission relies on the actual entry's recursion
contract. The stock guard protects live storage by skipping nested same-program
calls. That behavior cannot by itself guarantee required OS interrupt work.
Distinct instances preserve this bounded nesting, with additional code/data
storage. Bypassing the guard supplies neither correct execution nor evidence
against the verifier. [Lesson](../../../../../archive/lessons/private-stack-entry-guard.md).
NMI nesting, cross-CPU concurrency and a general compiler solution remain open.
Stage durations are retained as diagnostics, not isolated instruction costs.

Raw: `results/px3-private-stack-entry-20261010-04/` contains compressed serial,
verifier/kernel archives, IR, BPF/native/JIT disassembly, exact JIT bytes,
IP counts, commands and `summary.json`. `-01` retains the
[bare-tracepoint name failure](../../../../../archive/lessons/bare-tracepoint-name-suffix.md);
`-02` the saturated 1 MiB verifier log; `-03` the initial accounting assumption
that the bypass would preserve its entry-kind label. The final 8 MiB buffer
retains each 1,065,384-byte log; verifier budgets are unchanged.

Clang 18.1.3 uses `-O2 -target bpf -mcpu=v3`; GCC 13.3.0 builds the module.
The image is read in place from
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`: Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0/GNU ld 2.42, build #63,
2026-10-03 23:25:12 UTC. All admission/execution uses that image's stock
verifier/JIT. No canonical IR/BTF/image copy, product change or whole-image
batch is involved.

Reproduce: `python3 experiments/proto/archive/native-abi/private-stack-entry/run.py --out results/<new-run>`.
