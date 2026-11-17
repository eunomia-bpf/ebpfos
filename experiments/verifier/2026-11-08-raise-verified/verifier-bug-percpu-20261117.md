# 67 rows report our own verifier bug: an accepted per-cpu pointer hits the default arm

Census 934, batches 000–011. New family
`verifier bug: invalid PTR_TO_BTF_ID register for type match`: **0 rows in
census 917, 67 rows here** (`trace_vbprintk`, `blk_mq_submit_bio`,
`handle_fasteoi_irq`, …).

## The log

```
177: (18) r1 = 0xffffffff824bc528   ; R1=rdonly_trusted_ptr_trace_percpu_buffer()
179: (79) r1 = *(u64 *)(r1 +0)      ; R1=percpu_untrusted_ptr_or_null_trace_buffer_struct(id=19)
180: (b7) r2 = 1
181: (bf) r6 = r2
182: (85) call bpf_this_cpu_ptr#154
verifier bug: invalid PTR_TO_BTF_ID register for type match
```

All 67 rows pass a per-cpu field read out of a trusted per-cpu object
(`srcu_struct->srcu_ctrp`) to `bpf_this_cpu_ptr()`.

## The defect

Two lists must agree and do not:

- `percpu_btf_ptr_types` (verifier.c:11701) **admits** the register:
  `PTR_TO_BTF_ID | MEM_PERCPU | PTR_MAYBE_NULL | PTR_UNTRUSTED` is entry 7,
  added with the comment about `this_cpu_ptr()` being an offset addition.
- The switch that dispatches on the matched type (verifier.c:11858) lists
  `| PTR_MAYBE_NULL`, `| PTR_MAYBE_NULL | MEM_RCU`,
  `| PTR_MAYBE_NULL | PTR_TRUSTED` and the non-nullable forms, but **not**
  `| PTR_MAYBE_NULL | PTR_UNTRUSTED`.

`check_reg_type_with_state` therefore finds `type == expected` in the
compatible-type loop (`goto found`), reaches the switch, matches no case, and
falls into `default:` → `verifier_bug()`. The verifier accepts an argument
and then reports its own acceptance as a bug.

## The fix

`kernel` `b256d1a03`, pinned by main `fff6a84aab`:

```c
case PTR_TO_BTF_ID | MEM_PERCPU | PTR_MAYBE_NULL | PTR_UNTRUSTED:
	/* Handled by helper specific checks */
	break;
```

The per-cpu group requires no body: the switch's per-cpu arms only label the
register as handled, and the argument's own checks run after it. The other
newly admitted entry, `PTR_TO_MEM | MEM_PERCPU | PTR_UNTRUSTED`, never
reaches this switch — `found:` returns early when
`base_type(reg->type) != PTR_TO_BTF_ID`.

`verifier.o` builds (23:05Z, only the pre-existing `kstrtou64` warning).

## Status

Committed and pushed; **not in census 934's image** (that image is
`6f62d6e8f`). A Native rebuild picks it up, and the replay of one of these 67
objects proves it there. This one is not a relaxation: no rule changes, a
missing label is added.

## What it says about the earlier relaxations

A type added to a compatible-type set must also be listed in the dispatch
switch, or the acceptance becomes a `verifier_bug()`. The three census
families that went to zero between 917 and 934 (`percpu_ptr_or_null_`
276 + 199 + `rdonly_` 54) were admitted through this same set; this case was
the one member the switch missed.
