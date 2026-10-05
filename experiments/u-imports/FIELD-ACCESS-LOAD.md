# Per-program field declarations (2026-10-05)

Kernel `e07ffd605` accepts an administrator-supplied field declaration on
`BPF_PROG_LOAD` for a syscall component program. The standard syscall
program-type `btf_struct_access` callback matches the program's exact BTF
type ID, offset and size. The upstream BTF walker still checks member bounds
and scalar type. Read-only, untrusted and nullable pointers are refused, as
are pointer-valued destination fields. The declarations are scoped to one
loaded program, capped at one page of rows, and freed with that program.
libbpf and the guest loader pass an optional per-program table before load.
Loads without a table retain their previous behavior.

`program_fields.py` projects M3's exact writer and source candidates onto the
cut programs. `rebase_program_fields.py` requires the **whole BTF layout
version** to match the target image before changing a type ID. Of 315 input
rows, 286 rows for 134 programs matched a unique layout on the tested image;
29 were excluded, mostly because the target BTF has duplicate matching
struct layouts. `hrtimer_reprogram`'s `expires_next` declaration moved from
BTF ID 36527 to 36356 at byte offset 24, size 8. M3 calls these ownership
**candidates**: the table does not prove exclusivity, alias safety or
synchronization. The trusted runtime must decide which candidate rights a
component may actually receive.

In a focused four-vCPU KVM load of `hrtimer_reprogram`, the control verifier
stopped at the write to `hrtimer_cpu_base +24`. With its declaration it
accepted that scalar write and stopped at the next store, a pointer at `+32`.
That pointer field is not declared because the stock BTF write callback does
not verify the type or lifetime of the stored pointer. Both focused loads
were rejected; the field rule did not bypass the pointer check.
The focused comparison was repeated after kernel commit `e07ffd605` using
image SHA-256
`622580566d8a36a3c69cd1f1ba06ed988808a7ca7a0509ae01f84d3303067f8d`;
the same verifier steps and rejections occurred. Its source object was the
retained normalized copy from the paired run after shared result cleanup
removed the older source-object directory.

The full paired diagnostic used the same 891 frozen objects, image SHA-256
`f94eb07b846d520a4f6a9b7ea5ea32d62c872357bf6387dde63701439e865302`,
and libbpf archive SHA-256
`cf4768108f7a440587048318311841cf9341b24276d387ba2c9e2284aa60d09b`.
All nine four-vCPU guests in each arm completed with QEMU exit code zero.

| Frozen cut objects on paired image | Compiled | Stock admitted | Native permission | Exclusive map | KOperation permission |
| --- | ---: | ---: | ---: | ---: | ---: |
| No field declarations | 891 | 222 | 158 | 0 | 20 |
| Generated scalar declarations | 891 | 222 | 159 | 0 | 20 |

The admitted IDs are identical. Three first diagnostic strings changed: the
`hrtimer_reprogram` verifier advanced to the pointer store; two unrelated
cases had different console or libbpf diagnostic completeness. The native
permission difference of one is one of those later surfaced diagnostics,
not a newly denied call caused by the declaration.

This rebuilt image has different BTF numeric IDs from the pinned image.
**127** frozen objects encode a stale kfunc ID; none of those was admitted,
and 20 expose it as their first KOperation permission failure. The paired
run measures the declaration effect but is not an exact-image canonical set
result. The latest exact-image result remains **891 compiled / 224 admitted**,
with **165** native permission, **0** exclusive-map, and **0** unregistered
KOperation first failures. The declaration moved the paired result by
**0 compiled / 0 admitted**. The latest separate composition remains
26 substituted / 23 exercised; it was not rerun. Synthetic-entry admission
is not live execution; arena compatibility provides isolation, not
verification. Raw guest logs, decision tables and hashes are under
`results/u-field-access-20261005/`.
