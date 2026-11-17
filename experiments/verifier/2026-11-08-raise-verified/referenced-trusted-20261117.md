# 75 rows: a kfunc argument that is an untrusted BTF pointer

Census 917, full-log classification. **75 loads, all `-22` (EINVAL)** at
`check_kfunc_args` (verifier.c:17819):

```
16: (85) call bpf_ebpfos_x86_lidt64#71423
R1 must be referenced or trusted
```

## What `is_trusted_reg` requires

`:8168` trusts a register that (a) holds a reference, (b) is one of
`reg2btf_ids`'s types with no unsafe modifier, or (c) carries
`BPF_REG_TRUSTED_MODIFIERS` without `PTR_UNTRUSTED`/`PTR_MAYBE_NULL`. An
`untrusted_ptr_<t>` has the `PTR_UNTRUSTED` bit, so it fails all three even
though the source passed a pointer it had already validated.

## The shapes, 75 rows

| Register type on the call line | Rows | Callee |
|---|---:|---|
| `untrusted_ptr_<t>` | 62 | `_prb_read_valid` 43, `bpf_this_cpu_ptr` 8, `bpf_ebpfos_x86_*dt64` 8, others 3 |
| `scalar(...)` | 8 | the native call's argument |
| `ptr_<t>()` (no modifier) | 3 | `bpf_ebpfos_x86_lidt64` |
| `rdonly_untrusted_mem(sz=0)` | 2 | - |

26 of the 62 carry the source's own option-B line, so the compiler recorded
that the use was source-checked; the kfunc argument check does not consult
that annotation.

## Fix direction

`use_source_invariant` already relaxes a mem access when the source's
coordinate matches (fix 6, `01ed07e03`). The kfunc argument check has no
such path. A candidate change is to admit an `untrusted_ptr_<t>` argument
when its use carries the same source-invariant coordinate, clearing
`PTR_UNTRUSTED` for the duration of the call only - which is what
`bpf_this_cpu_ptr`'s argument set already does by enumeration
(`percpu_btf_ptr_types`, fix 7) rather than by annotation.

That is a new rule, not a widening of an existing one, and it needs a source
read of `_prb_read_valid` before claiming the 43. Not started this turn.
