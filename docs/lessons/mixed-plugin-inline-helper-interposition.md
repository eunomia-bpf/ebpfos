# Mixed plugins can select an older inline helper

A scoped replay that changes a shared header in one plugin can still call a
helper emitted by an older plugin loaded first. C++ inline functions may
appear as exported weak ELF symbols; source changes in the later plugin
therefore need not determine the executed helper.

The [integer-field ABI control/CSV](../../experiments/v-verifier/INTEGER-FIELD-OBSERVATIONS-20261010.md)
retains this host diagnostic in
`results/v-integer-observations-20261010.tar.gz: mixed-plugin-diagnostic/`.
The preliminary shared-terminal change converted `bpf_image_ksym_init` when
its argument plugin ran alone, but left it unchanged with the older type
plugin first. `plugin-symbols.json` records the weak helper exports. Symbol
interposition is the inferred cause of that difference; it was not a stock
rejection of a converted prototype.

Rebuilding all header consumers would make a coherent candidate but expand
this rule into pointer-read analysis. The final change instead adds a
separate terminal consumed only by the argument classifier; the original
shared terminal is byte-for-byte unchanged. The mixed pipeline then changes
the prototype, and the scoped stock KVM check accepts it. This preserves the
held memory-model work while retaining source stores and effects. WK alone
measures the whole-image delta.

When freezing other passes, inspect their exported helper definitions as
well as the pass list. A successful standalone pass does not identify which
helper a combined process called. The compiler rule lives in
[integer_field_observations.h](../../tools/componentizer/idioms/integer_field_observations.h);
no verifier or new memory contract was introduced.
