# Joined compilation in the 120-registration image context

Run `084455Z` has completed all 21,628 terminal compilation rows: **18,430
of 20,965 originals compiled**, plus **534 auxiliaries**. Field-authority
and load preparation continue with image `533673dfcfd0`, recipe `aa204a15a736`
and unchanged guest limits. Own-body admission, closure and BusyBox verdicts
for this run remain pending. The existing [checkpoint analysis/CSV](wk-20261013T084455Z.md)
records cause-only ranks, overlapping blockers and actual cache operations.

Canonical IR and source BTF match completed `025513Z`, whose descriptor
image differs. The compilation context delta is **−8: seven gains and
fifteen losses**. [All changed functions](wk-20261013T084455Z-compile-context-changes.csv)
retain preceding admission/closure flags for triage, not current verdicts.
Seven losses are bodies now marked as native boundaries; they receive no
eBPF body credit. The other eight fail compilation: five native callback
address stops (SC), one stack-limit failure (U), one argument ABI failure (V),
and one LLVM DWARF-emitter crash (WK triage). Changed compiler/native-image
inputs prevent assigning one causal commit or predicting admission gains.

`check_fastcall_stack_contract` exits codegen with **−11**, with retained
`llvm::DIE::getUnitDie()` and `DwarfDebug::finalizeModuleInfo()` frames. The
bad metadata producer is not isolated. It is now normalized as a DWARF
finalization crash, rather than LLVM's generic bug-report preamble. Native
function-address failures now share one normalized cause; symbol-specific
diagnostics remain a breakdown. These are reporting changes, with no retry,
compiler artifact change, new operation, instruction rewrite or verifier change.

The readback independently matches the original/auxiliary counts, all 22
changed names and the seven native exclusions. Forty-nine host controls pass,
including symbol-independent cause ranking, crash-frame normalization,
semantic-error precedence, loss CSV publication and archived reconstruction.
These controls issue zero compiler or KVM calls. Raw script, sources, actual
codegen failure, test output and comparison: `results/wk-20261013T084455Z/compile-context-readback/`.
[Key CSV](wk-20261013T084455Z-compile-context.csv). Raw is retained through publication.
