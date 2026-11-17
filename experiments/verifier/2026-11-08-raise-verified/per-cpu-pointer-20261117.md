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
