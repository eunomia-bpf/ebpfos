# Loop counter width — retained report

Commands retain their original repository working-directory context.

## Original README

# Loop counter width

**Question:** For the same bounded operation, does a 32-bit rather than
64-bit loop bound and counter reduce stock verifier work or JIT size?

**Setup:** Eight small programs: ascending masks `[1,3,7,15,23,31,47,63]`
or reversed masks × local 32/64-bit loop arithmetic × static/global linkage.
Eight branches select mask, mixed seed and result addition, then make one
shared call. Both scalar arguments and the result stay 64-bit. The callee
explicitly masks count with 63 and repeats unsigned
`x = x * 1664525 + 1013904223`; noinline, unrolling disabled. Since count is
at most 63, either local counter width represents every iteration. These
masks define the toy operation; they are not limits imposed on Linux work.

LLVM 18.1.3, O2, BPF v3, ordinary program BTF; stock Linux 7.1.8 #10 in
one-vCPU KVM with 4 GiB. The C++ loader attaches to raw `sys_enter`, executes
through getpid and compares against a native 64-bit recurrence in the guest.

**Result:** All eight loads passed and each matched 4,096 native cases:
**32,768 total**. Every object has 71 emitted/translated BPF slots, a
nine-slot callee, two callee arguments and one shared call in optimized IR
and machine code. Caller bytes match across widths before relocation;
static/global pairs have identical callee bytes. Narrow versions retain an
`i32` counter in optimized IR and 32-bit bound masking, zero test, counter
initialization, increment and comparison in emitted and loaded BPF. The
recurrence arithmetic remains 64-bit.

| Mask assignment | Linkage | Processed instructions, either width | Total / peak states, either width | Max states/instruction | JIT bytes, 64 / 32 |
|---|---|---:|---:|---:|---:|
| Ascending | Static | 679 | 23 / 20 | 4 | 372 / 368 |
| Ascending | Global | 381 | 11 / 11 | 3 | 372 / 368 |
| Descending | Static | 668 | 20 / 18 | 4 | 372 / 368 |
| Descending | Global | 381 | 11 / 11 | 3 | 372 / 368 |

All four globals report independent `recurrence` success. No stock limit
was reached; processed-instruction limit is 1,000,000. Complete level-one
logs are 101 bytes for statics, 169 for globals. Successful load return is
zero; saved errno 22 is retained from libbpf probing, not a failed load.
Cases cover every branch, all counts 0–63 plus large raw counts with those
low bits, four seeds and large selectors; input fields remain unchanged.
Cycles and load time were not measured; these are bounded execution checks.

**What it teaches:** Narrow local loop arithmetic saves four JIT bytes here
without changing proof work, state counts or BPF slot count. It does not
remove the static/global proof difference or establish a speedup. Width is
a code-generation fact to measure separately from verification cost;
[lesson](../lessons/px2-loop-counter-width.md).

**Raw path:** [results/proto-loop-counter-width-20261010/](../../results/proto-loop-counter-width-20261010)
(~2.7 MiB, compressed): source snapshots, optimized IR, objects, disassembly,
build commands, KVM serial/archive, full verifier logs, translated BPF,
native comparison output and audited summary. The initial host report
scanned the first IR definition instead of the named static callee;
`audit.py` corrects that metadata from saved IR and retains the initial
runner/summary plus final sources. No guest program or measurement changed.
Canonical image/library used in place; no whole-image compilation or load.

Reproduce with a new output directory:

```sh
python3 experiments/proto/archive/loops/loop-counter-width/run.py --out results/proto-loop-counter-width-rerun
```

**Next question:** For this same operation, does a countdown loop change
verifier work or JIT size compared with counting upward to the bound?
