# The negative offset refused after option B already rewrote trust

Census 950, `invalid negative access`. 678 rows print that text; 587 of them
carry an option-B line before the refusal, and 254 of those have it on the
refusing instruction with the register unchanged after it — the subset this
record explains.

## The 678, by what precedes the refusal

| rows | log before the refusal |
|---:|---|
| 372 | option B line, no earlier admission of any kind |
| 132 | option B line, and an earlier negative-offset admission |
| 83 | option B line, and an earlier outside-view admission |
| 82 | no option B line, no earlier admission |
| 9 | no option B line, an earlier admission |
| **678** | |

`alternatives_smp_module_del` (object-0_1407.o) is the clean case:

```
22: (79) r1 = *(u64 *)(r1 +0)     ; R1=ptr_or_null_list_head(id=3)
23: (1d) if r1 == r2 goto pc+14   ; compares against the list head address
24: (79) r3 = *(u64 *)(r1 -48)
   func#0 relies on verifier option B; name='alternatives_smp_module_del'
   R1 is ptr_list_head invalid negative access: off=-48
```

`container_of(entry, struct module, list)` reads at `-48`, which is the normal
shape of `list_for_each_entry`. The refusal prints **after** the option-B
line. (`ptr_list_head` there carries no trust information either way: it is
the literal `ptr_` plus the BTF name.)

## The cause: option B runs on the same instruction, before the check reads it

`use_source_invariant()` (`verifier.c:9882`) clears `PTR_MAYBE_NULL |
PTR_UNTRUSTED` from the register state at a listed source coordinate and adds
`PTR_TRUSTED`. `check_mem_access` calls it at `9954`, and samples
`probe_read = reg->type & PTR_UNTRUSTED` at `9949`, **before** the call.

The negative branch's admission test then reads `reg->type` again (`9345`):

```c
if (!(probe_read || (reg->type & PTR_UNTRUSTED)) || ...)
        return -EACCES;                      /* "invalid negative access" */
```

Measured, by whether the option-B line belongs to the refusing instruction
and whether the refused register is redefined after it:

| rows | option B | register |
|---:|---|---|
| **254** | at the refusing instruction | not redefined afterwards |
| 2 | at the refusing instruction | redefined afterwards |
| 60 | at another instruction | not redefined afterwards |
| 271 | at another instruction | redefined afterwards |
| 91 | no option-B line | — |

The 254 are the self-contained cause: one `check_mem_access` call where

1. `probe_read` is sampled while the register is still untrusted;
2. `use_source_invariant` clears `PTR_UNTRUSTED` and prints the option-B line;
3. the negative branch re-reads `reg->type`, the bit is gone, and the refusal
   is printed although `probe_read` is true.

`alternatives_smp_module_del`'s insn 24 shows that order: its option-B line
belongs to insn 24 and the refusal names insn 24.

Note on the type text: `ptr_list_head` at the refusal does **not** mean the
pointer is trusted. `reg_type_str` (`log.c:421`) builds `PTR_TO_BTF_ID` names
as the literal `ptr_` plus the BTF type name, so the printed name carries no
trust bit at all. (The `trusted_`/`untrusted_` prefixes come from
`PTR_TRUSTED`/`PTR_UNTRUSTED`, and both are clear here.)

## What remains unmeasured

The 331 rows whose option-B line belongs to a different instruction (271 of
them with the refused register redefined after it, so the admission is not the
one at the access), and the 91 rows with no option-B line at all. Those are
not this cause.

## Implemented, and proven on the object

`874866b96`-era image (job 954, 11:58:42) admits the fix: `use_source_invariant`
returns whether it applied option B, `check_mem_access` hands that to
`check_ptr_to_btf_access`, and the negative branch tests it beside `probe_read`.

Replay of `object-0_1407.o` (`alternatives_smp_module_del`, census 950
`R1 is ptr_list_head invalid negative access: off=-48`) on that image:
**verified**, `loader_rc` 0, no diagnostic. The same object was rejected in
census 950 and its guest died in census 953.
