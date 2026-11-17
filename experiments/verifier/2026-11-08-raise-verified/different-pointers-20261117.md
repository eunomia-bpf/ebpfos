# 369 rows whose diagnostic names one type twice

Census 934, batches 000–013. Family
`same insn cannot be used with different pointers (<t> vs <t>)`: **439 rows**
in the slice (0 in census 917, where the message carried no types at all).

## The text is collapsed

`reg_type_str()` (kernel/bpf/log.c:399) formats into `env->tmp_str_buf`, a
single buffer in the verifier environment. The refusal called it **twice in
one `verbose()`**:

```c
verbose(env, "same insn cannot be used with different pointers (%s vs %s)\n",
	reg_type_str(env, type), reg_type_str(env, *prev_type));
```

Both `%s` therefore read the same buffer, and the message always printed the
**second** type twice. `log.c` states the constraint above the function:
"reg_type_str() can not appear more than once in a single verbose()".

Printed pairs in the slice:

| printed pair | rows |
|---|---:|
| `untrusted_ptr_ vs untrusted_ptr_` | 213 |
| `scalar vs scalar` | 73 |
| `trusted_ptr_ vs trusted_ptr_` | 72 |
| `untrusted_ptr_or_null_ vs untrusted_ptr_or_null_` | 41 |
| `trusted_ptr_or_null_ vs trusted_ptr_or_null_` | 12 |
| `ptr_ vs ptr_` | 9 |
| `fp vs fp` | 8 |
| `ptr_or_null_ vs ptr_or_null_` | 6 |

Every row claims the two sides are the same type, which cannot trigger
`reg_type_mismatch()` at all. The types are in fact distinct — `reg_type_str`
does not print the BTF id, so two different structures' untrusted pointers
print identically — and the first side was simply overwritten before it was
read.

## The fix

`kernel` `536247266`, pinned by main `773d2ee685`: copy the first name into a
local buffer before calling the function again.

```c
char previous[80];

strscpy(previous, reg_type_str(env, *prev_type), sizeof(previous));
verbose(env, "same insn cannot be used with different pointers (%s vs %s)\n",
	reg_type_str(env, type), previous);
```

80 bytes covers the longest name the function can build: seven prefix flags
(33 bytes) + longest base name `dynptr_ptr` (10) + null postfix `or_null_`
(8) = 51, with room to spare. `verifier.o` builds (23:30Z, no new warning).

This is a diagnostic fix: no verdict changes, no rule is relaxed. It matters
because these 369 rows are the second-largest new family in the census and,
until now, the log could not say what the two types were.

## Why the family is large

`reg_type_mismatch()` compares only the `ptr_type` bits, so a load through
two different structures' `PTR_UNTRUSTED` pointers is a mismatch even though
both are probe-safe reads of the same width. Merging them is a candidate
relaxation, but it needs the real type pairs, which is what this fix prints.
