# Refresh the pipe/allocation compiler and collect complete object imports

Raw: `results/rt-pipe-compiler-refresh-20261018-01/`.

The same65 unique source names (46 pipe definitions plus23 allocation-related
roots) now use a complete committed compiler/header snapshot7637663b8, Clang/LLVM
18.1.3. Every lowering pass, code generator and source frontend is rebuilt from
that snapshot; runtime entry-preparation binaries, configured Linux source,
45-declaration image and native verifier stay unchanged. The preceding source
comparison used3ec4cbcff plus0acf73a4a and87c8ccea6; this is a multi-rule refresh,
not an isolated causal test of one compiler patch. Kernel remains ed435a749;
no kernel change, new KOperation or verifier/budget change.
[Identities](pipe-compiler-refresh-20261018-01-data/identities.csv),
[actual compiler binaries](pipe-compiler-refresh-20261018-01-data/compiler-tools.csv).

Two scoped KVM admission guests preserve every previous result: pipe25 compiled,
8 complete-object admissions and6 prepared entries; allocation-related18 compiled,
4 complete-object admissions and1 prepared entry. No compile/admission loss and
no gain. The12 storage-identity and8 indirect-target refusals remain on this
image. This is not the whole-image census or a complete allocation-path replay.
[Every root](pipe-compiler-refresh-20261018-01-data/source-comparison.csv),
[counts](pipe-compiler-refresh-20261018-01-data/source-counts.csv).

A separate native/compiled KVM pair uses the common named pipeline with ordinary
BusyBox FIFO traffic on CPU1. Five helpers link together5→0→5→0,25 entry-byte
checks pass and all native prefixes restore. Six foreground windows match
native;269 native and2,430 compiled FIFO payload checks pass across all command
phases. Actual compiled pipe_unlock calls total1,492,including1,420 on CPU1.
Other four entries are unobserved. Per-entry journals/quiescence remain; this
is not one atomic component transaction, individual state/effect equivalence,
layout migration or deliberately held old frames. Counters add work, so
per-call median/tail remain unmeasured.
[Readback](pipe-compiler-refresh-20261018-01-data/baseline/live/readback.csv),
[CPU counts](pipe-compiler-refresh-20261018-01-data/baseline/call-counts-cpu.csv),
[payload checks](pipe-compiler-refresh-20261018-01-data/baseline/background-checks.csv).

This adds0 names. The checked read-only coverage snapshot is3,572 linked/274
witnessed (four names above the preceding RT3,568 snapshot are concurrent work,
not RT credit);scheduler299/74,VFS206/29,BusyBox173/147. Largest refusal groups
remain20 missing imports,12 unbound storage identities and8 indirect target sets.
[All65 outcomes](pipe-compiler-refresh-20261018-01-data/baseline/outcomes.csv),
[classes](pipe-compiler-refresh-20261018-01-data/baseline/refusal-classes.csv),
[headline](pipe-compiler-refresh-20261018-01-data/baseline/headline.csv),
[bounded guest throughput](pipe-compiler-refresh-20261018-01-data/baseline/throughput.csv).

## One image request sees imports after the first failed extern

The shared `image` command accepts repeatable --import-objects source-result
receipts alongside --import-refusals. It reads actual compiled ELF undefined
symbols with llvm-nm and considers only existing catalogued function declarations.
The old first-error-only selector sees5 usable additions; complete object
inspection finds26 usable outside imports. Full declaration metadata/context
flags and current-image provider checks remain. An unreadable compiled object
fails preparation rather than silently reporting no imports. Nothing here
admits or authorizes a call: every resulting graph still needs actual-image
prototype matching, verification and entry/context checks.
[Command](../rt-component-runtime/README.md),
[complete selection/refusals](pipe-compiler-refresh-20261018-01-data/import-plan.csv),
[selected71-declaration input](pipe-compiler-refresh-20261018-01-data/native-set71.def).

The scan also finds alloc_pipe_info,free_pipe_info,put_pipe_info and the absent
round_pipe_size_ul inside the requested pipe component. Its source membership
makes them component_body_required,not new native forwards. Seven imports have
no checked declaration and three require unavailable native adapters. The
71-declaration image build is in progress at this checkpoint;26 selections
receive no admission/link credit yet.

All39 related host methods pass,including a real two-import ELF whose later
import is invisible in the first load error,metadata retention,component-member
refusal and an unreadable-object error. Initial host-test collection hit an
indentation NameError;the corrected tests pass and the preparation diagnostic
is retained separately. These are host controls,not KVM execution.
[Controls](pipe-compiler-refresh-20261018-01-data/host-controls.csv).

Disk: old pushed pipe/import source/runtime scratch and both previous raw
runtime pairs are retired after9c3d96c90;current inputs remain in two RT build
roots. The exact removed file/logical-byte totals are in the
[retirement extract](pipe-compiler-refresh-20261018-01-data/retirement.csv).
Neither complete functional unit nor the broad mutable-state PoC6 is accepted.
