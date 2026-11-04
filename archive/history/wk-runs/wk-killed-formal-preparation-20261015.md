# Recover preparation after a killed source-formal location

Scoped BusyBox `wk-busybox-open-scope-20261015T003254Z` stopped in its frozen
`8ab67c2ba` `units --prepare` tool with **SIGSEGV (−11)** before extracting or
compiling any root. No KVM load, admission or closure result was produced.
The sole whole-image controller continues independently with unchanged inputs.
The last completed scope remains **704 compiled /91 own-body admitted /78
closure-complete**. [Key diagnostic/control data](wk-killed-formal-preparation-20261015.csv).

An observation-only diagnostic, built against the complete frozen include
graph, repeats −11 on the same saved `bindings.bc`. Its function trace and
symbolized stack identify `tk_setup_internals` and the dereference of
`DbgValueInst::getValue()` in `sourceNativeConstantFormals`. LLVM permits an
empty metadata kill-location with one location operand and a null value;
operand count alone did not make the subsequent `value->getType()` safe.

The generic analysis now marks that source slot unresolved and refuses its
constant-formal mapping. It neither skips a missing live formal nor retains
an earlier constant across a killed binding. No executable source operation,
native interface, pointer authority, verifier rule or budget is changed.
The regression control crashes on the original analysis; all **26** final
controls pass, including killed constant, killed live input and kill after a
constant. All **five** positive bitcode outputs available before the baseline
crash remain byte-identical. The first test build used a protected LLVM
setter; its compile diagnostic and corrected public API use are retained.

With only that header changed in the frozen source include graph, the actual
saved-input full preparation completes, the complete inventory completes,
and `tk_setup_internals` extracts and disassembles to LLVM IR successfully.
These are host compiler diagnostics, not execution/admission evidence.
Canonical IR/BTF/images are read in place. The 147-MiB `bindings.bc` is the
existing generated input, not another canonical copy.

Compressed raw: `results/wk-busybox-open-scope-20261015T003254Z/prepare-recovery/`:
original stage/controller/identity and reader binary, symbolized trace and
diagnostic source, before/after/final controls, fixed preparation/inventory,
actual-function IR and `recovery-checks.json.gz`. The CSV records the exact
generated-input/output hashes and tested reader. The failed attempt remains
distinct from the planned continuation, whose compiler/image and support
identities must be recorded when it starts. The existing next-image worker
remains behind this scope's completed audit, exact publication and retirement.

After this fix and its evidence are pushed, resume the same scope from a
coherent committed compiler snapshot, retaining the completed-stage P9 cache
and the last audited real support bodies. Preserve the initial failure before
replacing stage files. The final report must name the resumed compiler and
compare actual verdicts with `221552Z`; no recovery or newly landed U/P/SC
rule receives admission credit in advance.
