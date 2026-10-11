# Pointer predicates

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain pointer null predicates as Boolean control flow before BPF instruction selection, including C's zero-extended Boolean operands | WK pending; scoped `bpf_prog_load_check_attach` regression reject → independent admit | Separate native/eBPF KVM guests: 8,192 pairs, zero differences |

WK `020934` lost this previously admitted body at `R7 pointer |= pointer
prohibited`. Its source IR already compares both pointers with NULL; LLVM
18.1.3 folds the combined Boolean into address OR during instruction
selection. The compiler keeps the comparisons in control flow, freezing only
the new Boolean branch condition to avoid introducing poison-triggered
undefined behavior. Original arguments, source effects, pointer contracts and
verifier limits remain unchanged. Numeric address-bit operations are excluded.

The frozen WK recipe reproduces the rejection and independently verifies the
repaired Linux global on the same L1 image: 171 processed instructions,
95 → 96 loaded slots. The final rebuild emits the identical executed object.
The generic control calls its exports with NULL, aliased and distinct objects
on every input; all six observation words match stock Linux #108 and the
separate native image. Three ordinary exports independently verify. Host
checks cover 128 truth-table cases, retained effects, excluded operations and
repeat preparation. The initial control rejected at pointer selection before
the predicate; its raw IR/output is retained. The final control supplies the
pointer relationships directly through its exports.

WK's four earlier V repairs remain admitted. Its 17 new pointer-access losses
remain held for U's field/phase evidence. The already-pushed unused-object ABI
repair awaits WK recovery; `set_sched_topology` stopped at BTF loading before
body checking. No whole-image run or load loop was launched by V.

[Key data](POINTER-PREDICATES-20261011.csv),
[WK selected rows](POINTER-PREDICATES-20261011.wk.csv) and
[all paired observations](POINTER-PREDICATES-20261011.cases.csv) cite
`results/v-pointer-predicates-20261011/`, compressed as the adjacent `.tar.gz`:
selected source unit, compiler snapshot/build commands, before/after objects,
named verifier records, generic control artifacts and both guest logs.
Canonical IR/BTF/images are referenced in place. Whole-image credit belongs
to WK's next containing full run.
