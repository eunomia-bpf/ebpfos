# Constructor writers on the allocator path

The compiler now records the previously omitted `md_blocks` stores in both
per-CPU chunk constructors. This repairs writer accounting; **it adds no
original-function admission**. In one scoped KVM group, `_find_next_bit`
and its real `find_next_clump8` caller retain admission. The allocator still
rejects nullable metadata-pointer arithmetic, and its real caller still
rejects the outer restart loop. These two cores remain U's only priority.

| Original function | Slots | Processed | Current result |
| --- | ---: | ---: | --- |
| `_find_next_bit` |282|430|Complete object admitted |
| `find_next_clump8`, with the real bitmap callee |297|433|Complete object admitted |
| `pcpu_next_md_free_region` |118|60|`R7 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first` |
| `pcpu_chunk_refresh_hint`, with the real allocator callee |341|53|`infinite loop detected at insn 40` |

## Compiler change

Both constructors obtain their chunk through a call returning opaque bytes.
The previous writer analysis could identify formal arguments and global
objects, but not this pointer, so it omitted every constructor field store.
[The C++ rule](../../../tools/componentizer/idioms/effect_field_writes.cpp) recovers
the declared record layout when every normal return selects exactly one
direct source call result or NULL. It checks the original return declaration
against the native prototype, including complete record members, nominal
identity, qualifiers and tags. Mixed returned objects, offset/integer-derived
returns, absent source declarations and changed native types refuse.
No function or allocator name selects the rule.

This identifies field destinations only. An opaque call supplies no allocation
identity, exclusive ownership, extent, pointee validity or lifetime. Every
such write remains an unresolved alias writer in the nullability analysis,
even when its declared field is recovered. L1 still checks each actual store's
destination, value and current function's authority. No reader is promoted.

| Source constructor | Pointer writer records before → after | Unresolved writers before → after | `md_blocks` |
| --- | ---: | ---: | --- |
| `pcpu_create_chunk` |0 →7|28 →28|Possible NULL; effective nullable |
| `pcpu_alloc_first_chunk` |0 →6|29 →29|Unproved allocation result; effective nullable |

The first constructor stores the allocation result before checking it for
NULL. Failure frees the partial chunk and returns NULL. A successful return
may have a stronger field state, but the declared returned layout does not
prove that state or account for intervening aliases and calls. The first-chunk
allocator's name is not a non-NULL proof. Both source records therefore keep
their construction/publication obligations. The allocator caller also needs
progress facts for its metadata-dependent restart; the already proved inner
scan bound cannot establish them. **What still stops the two:** no bitmap stop
in this scoped core/caller group; nullable allocator metadata and the caller's
unproved outer restart. Further array extent/index obligations remain unproved.

## Evidence

Ten host controls check three recovered constructor shapes and seven refused
shapes. All preserve the input IR, repeat deterministically and keep effective
field facts nullable. Five existing declaring-field identity controls and
25 source-field postcondition controls pass. Both analyzers are rebuilt from
the same frozen headers, with only the source change above differing. Their
executable hashes differ from the initial builds because the snapshot uses
different source paths; all seven measured modules reproduce the initial
writer/loading tables. The four original core/caller loading tables are
byte-identical between analyzers and to the actual KVM inputs. Loop bytecode
is the previous measured compiler output; this analysis rule changes no IR.

A representative private-storage constructor retains its source NULL branch,
NULL field store, scalar store and complete return. **2,048 complete records**
match separate native Linux and an independent expected-state calculation.
The comparison covers the complete input, result, exactly-once prefix,
pointer slot, scalar member and both neighboring words, including no-store
failure paths. The compiled fixture admits at45 processed instructions /4
states. Its private map storage does not establish allocation, publication,
native-object mutation or original allocator admission. Fixture field
declarations use its own source BTF; no fixture type is installed in L1.

Raw: `results/u-allocator-publication-20261013/`, compressed;
[2,090 extracted rows](allocator-writer-layout-20261013.csv),
[scoped runner](allocator-writer-layout-20261013.py). The archive retains
selected constructor/core/caller modules, compiler headers and tools, exact
objects, tables, fixtures and controls. Canonical IR, BTF and images are read
in place. The constructors were selected directly from the canonical IR;
the four core/caller objects retain the previous U scope and frozen WK084455
recipe. LLVM/Clang18.1.3, BPF v3, unchanged verifier limits. KVM scope:
four CPUs/4GiB; native and BPF execution: separate four-CPU/1GiB guests.
The helper's command receipt precedes its memory override; the separate
`cores-and-real-callers-executed-command.json.gz` records the actual4GiB
invocation. L1 image `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`;
native Linux `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.

**Annotations added0 / total1.** No new KOperation, source check, scan cap,
verifier change or whole-image batch. WK's containing admission and BusyBox
closure measurement remain pending; the scoped delta here is zero.
