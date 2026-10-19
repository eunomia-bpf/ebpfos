# SRCU read-side continuation, October 19

The original `__srcu_read_lock` and `__srcu_read_unlock` now emit BPF when the
diagnostic runs the existing production instruction-binding pass first.
Both source GS counter increments become the existing single-instruction
per-CPU operations. Both full barriers remain, using the existing exchange
lowering. The result has 29 instruction slots across the two named bodies.
No Linux body, verifier rule, limit or kernel image is changed.

This is **not a completed read-side pilot**. There is no admitted driver or
paired execution. The reader-only source group has two bodies, no external
calls and no source globals. Its actual owner is a separate dependency:

| Source selection | Definitions | Declarations | Storage objects | Missing storage |
| --- | ---: | ---: | ---: | ---: |
| Reader pair plus `init_srcu_struct` | 5,065 | 221 | 6,121 | 51 |
| Reader pair plus static `console_srcu` | 5,064 | 221 | 6,121 | 51 |

Both owner selections refuse unresolved calls and missing bodies, including
`preempt_schedule_thunk`, and missing storage such as `init_top_pgt`. These
are conservative source/reference inventories, not minimum closures. Neither
the real initializer nor its workqueue/timer dependencies has been omitted.
The emitted reader functions still need valid, non-NULL per-CPU templates
and their original field extents at the operations. Binding an instruction
does not supply that pointer contract, current-CPU storage, SRCU lifetime,
grace periods or reclamation. A private fixture cannot supply the requested
owner-export construction by inventing those pointer fields.

`run-type-contract-closures.py --type-btf` now invokes the existing C++
production binder using the supplied image's BTF. The final diagnostic
recognizes its emitted proof calls instead of trying to decode those BPF
bytes as another source x86 template. Real admission must still check every
operation's proof; this change neither admits an object nor bypasses source
instructions. Four unbound source-assembly controls still refuse without
output. The LLVM context test preserves the exact bound call and the source
compiler barrier. A historical atomic pipeline control refuses six LOCK
sites in both the previous and changed diagnostic: it lacks the descriptors
required by today's atomic lowering. That control is retained as a failure,
not counted as passing or as an admission regression from this change.

The memory-loop build recipes also regain the libbpf includes and shared
library now required by their production headers. The first user-memory
retry's missing-header failure remains in raw evidence; the corrected
recipe builds successfully. This is preparation repair, not user-copy
execution.

Source remains canonical Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`,
LLVM 18.1.3. Descriptor declarations come from frozen
`/workspaces/canonical/rt-single-record-20261018-03/vmlinux`; the compiler
finds 214 matching descriptors, of which the reader pair uses one twice.
No descriptor ID is guessed. Raw is
`results/v-type-closure-refresh-20261019/{srcu,srcu-product}/`, with commands,
original IR, reader ELF/disassembly, both complete owner diagnostics and
source graphs. Context/unbound controls and the failed historical pipeline
controls are in the same run root. The adjacent
[CSV](TYPE-CLOSURE-SRCU-20261019.csv) extracts results. Admissions and paired
cases remain zero; the adjusted-view replay is reported separately.
