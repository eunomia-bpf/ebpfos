# Round 11 register-constraint frontier

`register_frontier.py` matched each of the 53 round-11 `llc` first register
errors to its saved LLVM inline-asm call through the compiler's `!srcloc`
cookie. The raw compiler IR and logs are in
`results/p-kop-20261001/whole-tree-round-11/`; the generated report is in
`results/p-kop-20261001/register-frontier-round11/`. The committed TSVs
give every candidate and the ranked classes.

| First failing semantic class | Candidates | Source units | Needed generic work |
| --- | ---: | ---: | --- |
| Pointer-valued `lock cmpxchgq` | 41 | 1 | Typed pointer/state representation before the existing atomic proof can apply |
| `__put_user_*` | 7 | 6 | User-address/fault semantics and an admitted effect binding |
| `%gs:` decrement with zero flag | 3 | 3 | Typed per-CPU address and decrement/flag proof |
| `rep stosb` alternative | 1 | 1 | CPU-feature-selected memory operation semantics |
| Byte `xchg` | 1 | 1 | Eight-bit atomic proof and native binding |

The 41 compare-exchange rows are separate debugfs file classes in one source
unit, not 41 independent asm implementations. This report examines the first
register allocation error per candidate; it does not claim that resolving one
form would make any candidate compile. The round's measured whole-tree stages
remain **28/139 BPF codegen, 0/139 verifier, 0/139 takeover**. No new guest
execution was run for this classification; the preceding round-11 KVM log
records the 28 loader attempts. Arena compat isolation is not verification.
