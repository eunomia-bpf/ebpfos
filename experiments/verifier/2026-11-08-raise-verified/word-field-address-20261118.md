# A word field of pointer width is an address (the `rb_erase` gap)

`rb_erase` failed at `10: (79) r12 = *(u64 *)(r4 +16)` with
`R4 invalid mem access 'scalar'`, on a value that came from

```
3: (79) r5 = *(u64 *)(r1 +0)      ; R1=trusted_ptr_rb_node R5=scalar()
4: (bf) r4 = r5
5: (57) r4 &= -4                  ; clear the low flag bits
```

`rb_node->__rb_parent_color` is an `unsigned long`, and the read sits inside
a BTF field view, so all three ways a word took an address mark were false:
`outside_field_view` (option A did not admit it), `probe_read` (the source is
a trusted pointer), and `source.type & PTR_UNTRUSTED`. The alignment mask was
already handled by `28a07c914`; this was the step before it.

## The rule

A full 8-byte read that is **exactly one integer member of pointer width** is
an address; a word spanning two members, or naming a narrower member, is a
value. `btf_int_word_field()` decides that from the layout, with the same
member partition `btf_struct_walk` uses, descending nested structs and array
elements, and never accepting a bitfield (its bytes are shared).

Both marks carry the predicate: the positive path (`verifier.c:9616`) and the
negative-offset branch (`verifier.c:9387`) that returns before it, so one fact
is not tested two ways.

Files: `kernel/bpf/btf.c` (`__btf_int_word_field`, `btf_int_word_field`),
`include/linux/btf.h` (declaration), `kernel/bpf/verifier.c` (two call sites).
Kernel `b29602c77`, then `eb4b678bc` for the array descent.

## Correctness check against the image's own BTF

| type | off | size | predicate | why |
|---|---:|---:|---|---|
| `rb_node` | 0 | 8 | true | `unsigned long __rb_parent_color` |
| `rb_node` | 8 | 8 | false | `rb_right` is a pointer member |
| `rb_node` | 0 | 4 | false | half of the word |
| `rb_node` | 4 | 8 | false | spans parent_color tail and rb_right |
| `bpf_rb_node` | 0, 8, 24 | 8 | true | `__u64 __opaque[4]` elements |
| `bpf_rb_node` | 28 | 8 | false | spans two elements |
| `list_head` | 0 | 8 | false | `next` is a pointer |
| `hlist_node`, `rb_root` | 0 | 8 | false | pointer members |
| `page`, `folio` | 0 | 8 | true | `unsigned long flags` |
| `page` | 56 | 8 | true | `unsigned long memcg_data` |
| `page` | 0 | 4 | false | half of the word |
| `tty_bufhead` | 0, 8 | 8, 4 | false | pointer member, then `work_struct` |

## What the guest said

Replays on the rebuilt images, one object each, 6144 MiB / 1 load job:

| object | before | after |
|---|---|---|
| `object-0_1317.o` `rb_erase` | `R4 invalid mem access 'scalar'` at insn 10 | **advances to insn 232**, `R2 invalid mem access 'trusted_ptr_or_null_'` |
| `object-0_1221.o` `serial_core_unregister_port` | `R1 invalid mem access 'scalar'` at 240 | advances to `cannot access ptr member head ... size 4` — a 4-byte read, which the predicate correctly does not mark |
| `object-0_1888.o` `bpf_rbtree_remove` | `R1 invalid mem access 'scalar'` at 14 | 14 passes; advances to insn 19, `same insn cannot be used with different pointers (scalar vs trusted_ptr_)`. The array descent is what moved it |

Both remaining stops are different families (`trusted_ptr_or_null_`,
mixed-pointer `same insn`), not the address mark.

## The assumption this shares with everything already in the tree

A word marked this way may later be **stored through** with no fault-handled
form (`verifier.c:10227`: "A store has no fault-handled form to convert to; a
store stays plain"). So a field that is pointer-width and an integer but does
*not* hold an address — `page->flags` is the plain example, and it matches the
predicate — would let a compiled definition store through a value the
untrusted container supplied. The argument is the same one the existing
address-word mechanism uses: Native performed exactly that store through
exactly that word. It is an argument about fidelity to Native, not a proof
that the word is an address, and it is worth stating because the container is
untrusted input.

Loads through such a word are fault-handled (`probe_load`), so a wrong mark
there costs a zero read, not a fault.

## Reach

Measured on census 950 before the fix: **555 of its 1,435 `invalid mem access
'scalar'` rows** read exactly such a word from a trusted field —
`rb_erase` 39, `serial_core_unregister_port` 22, `pci_msi_mask_irq` 16,
`__page_cache_release` 7, `bpf_rbtree_remove` 6. The census that follows this
change measures the class, not this list.