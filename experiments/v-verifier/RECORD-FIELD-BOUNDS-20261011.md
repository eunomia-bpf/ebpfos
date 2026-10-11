# Complete fields in fixed global records

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Bound the existing row index for complete scalar-field loads/stores, including integral pointer fields; retain payload types and accesses | Scoped stock KVM: `set_emergency_nmi_handler` reject→independent admission and successful load. Containing WK full-run gain pending | Generic record exports: 8,192 separate native/eBPF KVM pairs, zero differences; all four rows, replacement/equality paths and neighboring fields; 512 distinct results |

WK `222602` rejects the callback-field access with an unbounded offset.
Its actual global contains four 32-byte records. The compiler retains the
original callback load/store, eight-byte alignment and barrier, bounding only
the row index. Complete integer representations of pointer storage also
qualify. Partial, atomic, escaping, wrapping, dynamic-subfield and per-CPU
accesses remain excluded. No pointer-provenance, write or invocation contract
is added; U's memory-model obligations remain held.

Only the offset plugin changes against frozen WK `002309` artifacts:
13 body instruction slots in both arms; stock work 16 rejected→22 accepted
instructions. The final compiler emits the exact object loaded in KVM.
Latest completed WK has zero admission losses; no whole-image round ran here.

LLVM 18.1.3/BPF v3; canonical stock KVM for focused admission and the separate
native oracle; image #108 (`7ed994436eae…`) for eBPF execution. The generic
configure/update/read exports independently verify (95 processed instructions)
and build their own state. They compare stored callback representations,
without invoking callbacks; this executes generic records, not the Linux body.
Host controls pass 1,245 pairs, 36 supported forms/52 exclusions, repeat
stability and native preservation, plus 98 existing record pairs.

The first comparison omitted the existing scalar argument pass and failed
`FUNC_PROTO` size before executing any eBPF case; its logs remain retained.
The corrected control uses explicit member accesses and the production
argument lowering. Raw `results/v-record-field-bounds-20261011/`, compressed
as `results/v-record-field-bounds-20261011.tar.gz`, retains both attempts,
commands, compiler artifacts, derived units and guest logs. Canonical
IR/BTF/images are referenced in place. [Key CSV](RECORD-FIELD-BOUNDS-20261011.csv),
[paired outputs](RECORD-FIELD-BOUNDS-20261011-cases.csv).
