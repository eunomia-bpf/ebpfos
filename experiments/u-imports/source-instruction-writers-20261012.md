# Recover instruction pointer destinations before lowering

The source write-table pass now identifies the same typed CPU pointer producer
as instruction lowering. This repairs the stage gap found by WK after
`625f8e628`: the emitted r0 description recovered the nofault counter field,
but WK builds its write table from original assembly before that description
exists. Both the increment and cleanup decrement remained unresolved there.
The new source analysis recovers exactly the four-byte task counter entry;
no executable source instruction or field nullability changes.

WK's [next containing check/CSV](../../archive/history/wk-runs/wk-hubs-20261012T095558618097Z.md)
contains `625f8e628`, with six-hub delta **0 compiled / 0 admitted / 0 closed**
and no diagnostic changes. Its old verifier image `2038aa1b6991` stops nofault
before its body at an unsized argument, so that run does not accept the
candidate's nofault store path. Its source-write diagnostics, inspected before
published raw retirement, showed `unproved_instruction_pointer` at both
counter stores. The selected original-source before/after tables in this
experiment reproduce the omission and its repair. The [containing check/CSV](../../archive/history/wk-runs/wk-hubs-20261012T102613202936Z.md)
for `c9848152db5e` has finished: thirteen real source units emit, four own
bodies admit and four recorded closures complete, with selected-hub delta
**0 compiled / 0 admitted / 0 closed** and no diagnostic changes on the
same old image. Nofault remains unchecked at its unsized argument there.
The source repair therefore has **zero original admission gains**; the
matching-image controls below establish the repaired store path. Both
containing result/comparison records are retained with this experiment.

The C++ analysis reuses the existing instruction decoder: one 64-bit GS MOV,
exact output/input constraints, no extra instruction, displacement, index or
unsupported prefix/clobber. Source binding reuses the existing native per-CPU
symbol, type, initializer and pointer-producer checks. Its native FUNC must
return the matching pointer and take no arguments; the source asm's address
operand supplies the slot identity, not a native function argument. Emitted
instruction results retain the previous prototype checks. Neither a plain
pointer slot nor assembly spelling alone supplies a destination type.

Decoding and lowering now share one read-description routine. Source analysis
creates no instructions; lowering still emits the same indivisible native GS
read, source ordering and memory clobber. A frozen compiler pair, differing
only in that refactor, produces byte-identical complete ELFs for the actual
source fixture. Its executable sections also match the object executed below.
The ordinary integer-to-pointer, width, field, address-space, owner, value and
modeled-lifetime checks remain intact. No NULL check or budget is added.
Annotations added **0**, U total **1**; effective field nullability stays
conservative.

[The CSV extract](source-instruction-writers-20261012.csv) records **59 host
controls**: thirteen original-source cases, fifteen emitted-result controls
and thirty-one field-fact compatibility cases. Original/spacing/volatile and
memory-clobber variants identify the field. FS/plain/narrow/extra-instruction/
shifted/LEA/unknown-clobber/uninitialized variants do not. Source files remain
unchanged by analysis. Zone and ring retain identical scalar/load/pointer
and nullability tables on their original matching image. Their nullable
formal/descriptor and construction/publication barriers remain open.

Five primary KVM load controls use tables extracted **before** instruction
lowering. Each before/after pair loads the identical ELF on the identical
image with the identical loader:

| Body | Before | After |
| --- | --- | --- |
| Original `copy_from_kernel_nofault` with actual callees | Missing field authority, 23 processed | Possibly NULL source passed to trusted fault-read argument, 34 processed |
| Balanced current-task counter fixture | Missing field authority, 46 processed | Global source independently admits, 86 processed |
| Fixture authority assigned only to its caller | Missing field authority, 46 processed | Still rejects |

The original body is load-only. A fresh differential executes the balanced
counter fixture and the same C body under separate native Linux, in two
four-vCPU KVM guests: **1,024/1,024** records match, counter zero before, one
inside and zero restored, with unchanged input/reserved words and zero errors.
The eBPF arm uses the actual calling task. The native arm uses a private GS
pointer slot and private pointee. This checks this instruction/scalar-store
family, not native kernel nofault copying, fault recovery, interrupts/NMI or
publication. The fixture retains the actual Linux slot type and initializer
closure; its initializer's real restart callee is linked, not substituted.
The initial missing-callee object-open failure is retained and never counted
as an admission or execution. The test executor uses the existing internal-map
ownership preparation for that retained data, without a native execution path
in the eBPF guest.

Raw: `results/u-source-instruction-writers-20261012/`, compressed original
source/table controls, compiler commands/snapshots, paired generated IR/ELFs,
verifier logs/JIT, guest consoles/output archives, WK result/comparison,
differential records and hashes. Compiler snapshot `001c8bfca` plus these two
C++ changes; LLVM **18.1.3**. Actual L1 candidate image
`b08eed32ca0aa060e493d988fca405cb66a1c320ebdf7f27a6d34f61ee82a236`,
companion BTF/vmlinux
`80371effedd7c55f22b3ae026076da3b7a857081b7ad083fe4a52e5d97d10608`;
separate native image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
The private candidate's actual bytes identify it; no fixture-free kernel
revision is claimed. `identities.json.gz` records new field-tool, paired
assembly plugins, executor/object and BTF hashes; `compiler-pair.json.gz`
records both identical ELF hashes. Kernel source/gitlink and verifier limits
are unchanged. Only affected selected units ran; no whole-image batch or
canonical IR/BTF/image copy.
