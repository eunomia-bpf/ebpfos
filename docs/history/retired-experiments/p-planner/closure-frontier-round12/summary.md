# Round 12 closure frontier

`closure_frontier.py` scanned the saved retargeted LLVM IR and all `llc`
diagnostics for the 110 codegen failures in the fixed 139-candidate round.
It found at least one observed group in every failed closure. These are
overlapping groups, so the component counts must not be added. The raw IR and
logs are under `results/p-kop-20261001/whole-tree-round-12/`; generated raw
TSVs are under `results/p-kop-20261001/closure-frontier-round12/`.

| Observed group | Closures | Source units |
| --- | ---: | ---: |
| BUG trap asm | 73 | 20 |
| x86 register constraint | 56 | 12 |
| Pointer-valued atomic compare-exchange | 43 | 1 |
| Per-CPU or current-task access | 38 | 24 |
| BPF call ABI | 26 | 15 |
| Static branch asm | 26 | 13 |
| Full memory barrier | 18 | 14 |
| Eight-bit atomic operation | 8 | 7 |

The TSVs list all 17 observed groups and all affected components. Fifteen
closures have just one observed group: five per-CPU/current, five call ABI,
two BUG trap, two full barrier, and one eight-bit atomic. This is **not** a
forecast of 15 codegen gains: `llc` can expose a later failure after a rule
removes the first one. The earlier generic full-barrier KOperation trial did
exactly that and remained at 27/139 codegen, so that trial stays inactive.

The byte atomics in `binfmt_misc` have no equivalent single-byte BPF atomic
proof. Replacing a locked byte update with an ordinary byte load/store would
lose concurrency semantics. BUG asm also includes warning sites that resume
after the exception, so a noreturn proof would not preserve their behavior.

This step changes diagnostics only. The last measured whole-tree result stays
**29/139 BPF codegen, 0/139 verifier, 0/139 takeover**; all 29 ELF loader
attempts and their real 4-vCPU KVM evidence are in round 12. Arena compat
isolation is not verification.
