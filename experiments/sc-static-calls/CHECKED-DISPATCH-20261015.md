# Checked indirect dispatch PoC — 2026-10-15

| Group / rule | Size | Advanced / admitted / lost | Differential test |
|---|---:|---|---|
| Canonical source calls → typed L1 entry, checked against BTF and the native C ABI catalog | 9 calls in 7 functions | 7 calls in 4 functions advanced; admitted 0; LLVM verification losses 0 | 8 representative signatures × 64 host inputs agree |
| Function addresses → typed symbol-reference accessors | 5 uses / 3 symbols | All 5 uses in 2 functions advanced; admitted 0 | Returned symbol address agrees; original private definition retained |
| Guard / publication prerequisites | 8 host-native catalog entries | 4 malformed/special ABI controls refuse; no kernel admission claim | 5 invalid targets trap, including an unregistered function with a matching prototype; 86 compiler controls pass |

The union advances **5 of 7 source functions**, with all seven still LLVM-valid.
This is not a stock-admission loss comparison. The two missing source prototypes
(`notifier_call_chain`, `__traceiter_initcall_start`) remain unchanged. The
completed WK BusyBox headline stays **82/1,012 closure-complete**; this PoC has
no KVM run, L1 registration or whole-image result. Raw JIT/module addresses,
more than four direct arguments, and global-initializer references remain open.

P handoff: generate entries with `CheckedDispatch` in the actual native module
so private symbols retain their definitions; run `native-function-catalog`
before final native optimization. The catalog refuses changed formals, fastcc,
weak definitions and original flagged kfuncs. The internal kernel guard also
refuses stronger declared native effects. Register the generated `.def` using
the ordinary native-set path, retaining argument/context/result checks, then
run `ebpfos-checked-indirect-lower` before the existing indirect lowering.
Published eBPF ABI entries still need P/RT's lifetime interface; no raw JIT
address is accepted. Default WK pass ordering is unchanged pending that image.

[Key data](CHECKED-DISPATCH-20261015.csv). Raw:
`results/sc-checked-dispatch-20261015/evidence.tar.gz` (source snapshots,
commands, failures, generated entries and all host observations). Canonical
IR/BTF are borrowed in place: `d391012a6ba4` / `2148e80a7b61`, LLVM 18.1.3,
pahole 1.25. The kernel objects compile with the recorded GCC/configuration;
no verifier code, budget or KOperation changes.

The stock-helper comparison was corrected after the initial commit:
`bpf_kallsyms_lookup_name` exists, but its current-credential failures and
name lookup differ from an exact linked C function reference. No compiler
change or new execution follows. Source excerpts are retained in
`results/sc-checked-dispatch-20261015/helper-audit-correction.json.gz`.
