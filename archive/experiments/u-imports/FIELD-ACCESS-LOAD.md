# Per-program field declarations (2026-10-05)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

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

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-field-access-20261005/`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#field-access-load).
