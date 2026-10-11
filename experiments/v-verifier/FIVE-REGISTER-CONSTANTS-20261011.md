# Five remaining call arguments

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Substitute literal scalar and constant pointer inputs in real source bodies; use all five registers when five inputs remain | WK pending; one scoped ACPI argument-count compilation failure removed | Separate native/eBPF KVM guests: 8,192 pairs, zero differences across six words |

`acpi_ds_eval_buffer_field_operands` now compiles after substituting the
original `i16` opcode in its six-input `acpi_ds_init_buffer_field` call.
The baseline reproduces the argument-count failure under WK `052645`'s
seven lowering stages; the candidate emits a 97,832-byte object. The original
helper interface and remaining dependencies stay required. This is compilation
feedback for one source root, with no Linux admission claim or owner batch.

The reused generic memory control constructs five cells through its compiled
exports, chooses two constant-argument bodies and exercises aliased pointers.
Stock Linux #108 independently verifies three exports (286 processed
instructions); native Linux boots separately with the same inputs. LLVM
18.1.3, verifier rules and limits are unchanged. Host checks cover narrow
constants, a sixth NULL pointer, source/debug types, dynamic exclusions and
repeat preparation; 14 existing memory-inlining controls also pass.

Three earlier attempts retain zero eBPF cases: an unused scalar argument
loses its physical input move, an incomplete existing type pipeline rejects
a nullable access, and a successful load misses the emitted BTF root in its
name query. Corrected control inputs, the existing passes and the emitted
name produce the final comparison; these are not additional compiler rules.

[Key data](FIVE-REGISTER-CONSTANTS-20261011.csv) and
[paired observations](FIVE-REGISTER-CONSTANTS-20261011.cases.csv) cite
`results/v-five-register-constants-20261011/`, compressed as its adjacent
`.tar.gz`: source snapshots, scoped inputs, compiler tools, executed artifacts,
recipes and guest logs. Canonical IR/BTF/images remain references.
WK's [two selected regression cohorts](../../docs/history/wk-runs/wk-early-losses-20261011T0634.md)
recover 207/214 prior losses without isolated rule attribution; six pointer
rejections remain held for U's field/phase evidence and one root is unchecked
because guest BTF is unavailable. Whole-image credit awaits WK's full table.
