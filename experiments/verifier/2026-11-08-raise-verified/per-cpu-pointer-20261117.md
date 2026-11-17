# The per-cpu helper-argument refusal (340 rows)

Census `raw/verified-census-20261117T122029Z`, batches 000-007 (8 of 17),
retained `first_diagnostic` text:

| Retained text | Rows |
|---|---:|
| `R type=percpu_ptr_or_null_ expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_` | 276 |
| `R type=percpu_untrusted_ptr_or_null_ ...` | 29 |
| `R type=rdonly_percpu_untrusted_mem ...` | 33 |
| `R type=scalar ...` | 19 |

All of them pass a per-cpu word to `bpf_this_cpu_ptr`, whose `arg1_type` is
`ARG_PTR_TO_PERCPU_BTF_ID`. That set held only the three non-nullable typed
per-cpu forms, so any per-cpu pointer the source had not null-checked was
refused, and so was a `void __percpu *` (no typed pointee, `sz=0`).

The source shape, `srcutree.h:292-295`:

```
struct srcu_ctr __percpu *scp = READ_ONCE(ssp->srcu_ctrp);
this_cpu_inc(scp->srcu_locks.counter);
```

`this_cpu_ptr()` is `SHIFT_PERCPU_PTR(ptr, my_cpu_offset)` - a pure offset
addition, so a NULL input yields NULL and an untyped input stays untyped. Two
changes, one rule:

- `percpu_btf_ptr_types` gains the nullable typed forms and the two untyped
  `PTR_TO_MEM | MEM_PERCPU | PTR_UNTRUSTED [| MEM_RDONLY]` forms. A typed
  per-cpu memory object is not listed, because `this_cpu_ptr()` would drop
  the size it carries.
- `bpf_this_cpu_ptr`'s result keeps `PTR_MAYBE_NULL` when its argument was
  nullable (`returns_nullable_percpu`), because otherwise a dereference the
  source left unguarded would be accepted as if the pointer were non-NULL.
  The `MEM_RCU` -> `MEM_ALLOC | MEM_RCU` result branch builds its type
  independently and is unaffected.

`bpf_per_cpu_ptr` shares the argument type; its proto already declares a
nullable result, and its own `cpu >= nr_cpu_ids` NULL return is unchanged.
Ordinary nullable object pointers keep `Possibly NULL pointer passed to
helper arg`.

The 19 `scalar` rows are the compiler's: `stage_microcode` opens with
`r1 = 28; *(u32 *)(r1 + 0)`, a GS-relative read lowered to a bare constant.

Verification is pending an image: the kernel commit is `8b1e8e6c5`, built
into `verifier.o` (15:15), and job 922 rebuilds the Native image after
KOPS's 921 finishes.

## The compiler's constant-base loads (322 rows)

Beyond the helper-argument family, 322 of the `invalid mem access 'scalar'`
rows open the failing access as a constant base:

```
36: (b7) r7 = 0                     ; R7=0
51: (61) r1 = *(u32 *)(r7 +80)      ; R7 invalid mem access 'scalar'
```

and `stage_microcode` as `0: (b7) r1 = 28; 1: (61) r1 = *(u32 *)(r1 +0)`.
Those are addresses that the source reached through a base the lowering
folded to a constant: a per-cpu word at a known offset (`mov %gs:28`), or a
zero-based static address. Neither reaches `native_seq_memory_load`'s per-cpu
branch, which requires an `R_X86_64_32S` relocation against a per-cpu
symbol, and neither carries a base register the verifier can type. The
refusal is correct for the instructions as emitted; the defect is in the
lowering, not in a verifier rule, so no verifier relaxation is claimed here.

## Why the result has to stay nullable

`bpf_this_cpu_ptr`'s proto returns `RET_PTR_TO_MEM_OR_BTF_ID | MEM_RDONLY`
with no `PTR_MAYBE_NULL`, so relaxing only the argument set would turn

```
R1 = percpu_ptr_or_null_<t>      (NULL on a path the source does not test)
R0 = bpf_this_cpu_ptr(R1)        -> R0 = ptr_<t>        (non-null)
R1 = *(u64 *)(R0 + 8)             -> accepted
```

into an unchecked dereference of possibly-NULL memory. The argument is
relaxed and the result keeps `PTR_MAYBE_NULL` whenever the argument had it
(`returns_nullable_percpu`), so the null test the source wrote is still the
one that guards the load. The `MEM_RCU -> MEM_ALLOC | MEM_RCU` result branch
constructs its own type and does not read `ret_flag`, so it is unaffected.
