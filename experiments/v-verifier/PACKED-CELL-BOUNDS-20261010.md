# Packed integer result bounds

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Fold scalar reads through two constant-address PHI inputs; expose the packed cells' actual unsigned maximum with an identity remainder | Scoped canonical stock: +1 independent `acpi_ps_get_opcode_name`. Containing WK full-run delta pending | Generic rule control: 8,192 separate native/eBPF KVM pairs, zero differences across six output words |

Completed WK `162136` has zero losses. Its map-bound rows include two readers
of the same immutable opcode-index tables. Core allocator
`kmalloc_size_roundup` instead reads an initialization-time mutable table;
its initializer supplies no permanent result bound and remains excluded.
The rule adds no memory contract or verifier change; the 32-word limit stays.

The opcode-name reader's two byte allocations have 256/137 cells and actual
maxima 130/127. Its original load rejects (`value_size=3144 off=6120 size=8`);
PHI folding alone still rejects. Exposing the initializer maximum preserves
each result and admits the named global: 26→252 root instruction slots,
24→963 processed verifier instructions. The complete load returns zero.
`acpi_ps_get_arg` gets past its map read but still exceeds the stock
8,193-jump limit (122,730 processed instructions); it gains no admission.
WK `181917` froze its table plugin before this rule. WK alone measures the
containing image run; no whole-image loop was launched here.

The control initializes 131 mutable payload words through its own compiled
export, then indexes them through the chosen immutable byte table, preserving
volatile choice effects. Both exports independently verify: 137 translated
slots, 1,767 processed instructions. Separate native Linux #10 and eBPF
execution image #108 match all cases, with 5,671 distinct combined results.
LLVM 18.1.3/BPF v3. Host diagnostics retain unsigned/zero/full-width maxima,
partial words, wrapped addresses, effects, 18 PHI/select exclusions and
repeat/native-target preservation. Four table suites pass.

Raw `results/v-packed-cell-bounds-20261010/`, compressed as
`results/v-packed-cell-bounds-20261010.tar.gz`, retains scoped objects,
compiler inputs, commands and guest logs, including failed snapshot/retry
preparation. Canonical IR/BTF/images were referenced in place.
The first publication's whitespace check flags CSV CRLF but does not stop
its commit; a follow-up converts both extracts to LF with all cells unchanged.
[Key CSV](PACKED-CELL-BOUNDS-20261010.csv) and
[case CSV](PACKED-CELL-BOUNDS-20261010-cases.csv) retain verdicts and all pairs.
