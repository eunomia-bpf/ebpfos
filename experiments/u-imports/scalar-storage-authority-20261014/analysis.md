# Recover scalar source write authority

The complete current **three-function field-authority group gains two
independently verified bodies and two complete KVM loads**:
`__x64_sys_arch_prctl` and `signal_setup_done`. There are no losses. All three
initial field-authority stops clear. [Six paired verdicts and 2,048 differential
records](data.csv) retain the results. Containing WK acceptance remains pending;
this is no new BusyBox admission or execution total.

| Original function | Before | After |
| --- | --- | --- |
| `__x64_sys_arch_prctl` | Missing task flags write, offset0/8 | Body and complete load admit, 100 processed instructions |
| `signal_setup_done` | Missing task bitfield write, offset1032/1 | Body and complete load admit, 62 processed instructions |
| `rcu_qs` | Missing CPU union write, offset155152/1 | Clears write stop; rejects a reloaded RCU node at native lock argument0: possibly NULL, 32 processed |

The exact three WK163005 ELFs are used in both arms, with their original
callers and retained callees. Only the pre-load source write tables differ:
six compiler-derived rows are added, one for the flags word, three for signal
state, and two for CPU union bytes. No instruction, prototype, pointer value,
native binding, KOperation, kernel rule or verifier budget changes.

The compiler had omitted a decoded locked bit update from the source table,
refused scalar union storage, and left out the original signal bitfield RMW
and fixed zero-fill. The [memory-model rule](../../../docs/idioms/memory-model.md)
now records these exact source spans. The existing MC decoder supplies the
locked update's address and width without emitting IR; unknown register
indices that could select another word refuse. Scalar overlays require every
alternative to contain scalar storage only. The existing bitfield proof checks
the same old cell, complete changed fields and preserved other bits; it is
reused rather than replaced. A fixed source zero-fill names scalar spans and
whole pointer cells, with padding and pointer overlays refused. L1 retains
every actual stored-value, nullability, address-space and lifetime check.
The pointer-free storage predicate is shared with the existing layout matcher.

All **182 host controls pass**:26 scalar-region,18 source-span,6 decoder-query,
36 existing field,21 source CPU-store,55 pointer-fact and20 storage compatibility
checks. The old field tool fails the new positive union case. Refusals cover
pointer-bearing overlays, padding, partial pointer zeroing, a stale bitfield
load, unknown zero-fill length and bit-string indices outside the selected
word. Decoder queries preserve the in-memory source IR. Pointer-field facts
retain zero read promotions. Final common-helper consolidation reproduces all
three measured authority tables exactly; the new default locked-bit emitter
also reproduces the measured representative ELF byte-for-byte.

The private representative completes **2,048 matching records** in separate L1
and native Linux KVM guests. It performs a locked bit set with carry, a scalar
union store, a bitfield update preserving neighboring fields, and a16-byte
zero-fill over a pointer slot and scalar field. Every result and output word
matches, including old carry, preserved neighbors and zeroed storage. Source
barriers retain the operations through optimization. This instruction-family
test uses private stack storage; it does not execute the original syscall,
signal or RCU bodies, and it does not establish their real caller protocols.
The original-body scope supplies the changed authority/admission evidence.

Regressions were checked first: latest completed WK163005 assigns no admission
loss to U. U's largest group remains19 ownership failures. The preceding
[complete caller check](../ownership-callers-20261014/analysis.md) found a real
conditional NULL input and missing stored/callback lifetimes, so no stronger
nullability contract is invented here. The independent field-write group is
repaired while those obligations remain open.

The allocator stops remain unchanged in WK163005: `pcpu_next_md_free_region`
rejects scalar memory access through R0 at instruction76;
`pcpu_chunk_refresh_hint` rejects the native `pcpu_chunk` argument as a
non-scalar-only record at instruction35. Both are V's current pointer/type
failures. Production annotations added **0**, existing total **1**; no test
safety annotation is added.

Compressed raw evidence is **`results/u-scalar-storage-authority-20261014/`**.
`scope-*` contains the final single paired group, four CPUs/4096MiB, named
level2 verifier logs and unchanged limits. The initial same-result scope's
helper recorded1024MiB despite a4096MiB wrapper override; its records remain
under `initial-scope-*`. The final wrapper mutates the recorded argument list
and the scoped group is repeated with correct4096MiB launch evidence.

`effects-bpf-*` and `effects-native-*` are separate four-CPU/1024MiB execution
guests with complete output markers and zero return codes. The first BPF
attempt stops at libbpf relocation before verification: the fixture omitted
the ordinary always-inline stage for compiler barrier helpers. It executes
nothing; `initial-effects-bpf-*` is retained. The corrected fixture keeps the
original source operations and includes that production inlining stage.

The matching L1 image is `1a673131a445353f2de666662e90f5970b475288385fb250b829fd95f3652083`,
BTF `80c46fc79ff1757cacb54294ef133dc6d225ebbaede89ee74973508c06dff9a8`,
checker `215e4ffe8`. The separate native image is
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`. Actual compiler/loader hashes,
source archive and selected cache recipes are retained in the raw identity
and compiler/input archives. No canonical IR, BTF or image was copied; no
whole-image batch ran. Raw is retained.

Reproduce by restoring the three selected cached prefixes/ELFs with
[restore.py](restore.py), rebuilding the field tool from the recorded source
snapshot, then running [prepare.py](prepare.py) and [scope.py](scope.py).
Run [execute.py](execute.py) with `build`, `bpf`, and `native`, and
[report.py](report.py) to check the paired records and regenerate the extract.
