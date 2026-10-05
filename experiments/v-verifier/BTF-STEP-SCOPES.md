# Resumable implementation BTF, 2026-10-05

The C++ LLVM loop-step lowering now describes its private continuation
implementation with its actual argument list and local linkage. It preserves
the source type graph, parameters, locations and compile unit. The stock
checker and its limits are unchanged. No removed Python generator, source/IR
text generator, kernel-source rewrite or ELF repair is used.

## Observed loss and repair

In the largest remaining type-offset cluster, `mutex_trylock` and
`down_read_trylock` retain their source parameter nodes and a compatible
native record description. Their resumable implementations acquire an extra
continuation pointer in LLVM IR, but `CloneFunctionInto` retains the original
global one-argument debug signature. LLVM emits that signature into BTF even
though the implementation already has internal LLVM linkage. Stock global
call checks then reject whole-record accesses of 24 and 32 bytes against an
anonymous eight-byte embedded record.

The correction belongs to the cloning operation in
[loop_steps.cpp](../../tools/componentizer/plan/loop_steps.cpp). It creates a
local implementation subprogram, appends the actual continuation-pointer
type, and remaps the source signature, retained nodes and instruction debug
uses through one metadata graph. Recovered native types can themselves be
scoped to the source subprogram; remapping the variables without the
signature leaves different parameter type nodes. The complete remap keeps
them identical. Actual source compile units remain module roots.

The continuation parameter has a valid BTF identifier and a whole-value
debug description. Retained source parameters are installed after DIBuilder
finalization, which otherwise overwrites them. The initial diagnostic with
unnamed arguments produced invalid BTF that libbpf discarded; its rejection
shift is not evidence of successful type propagation. That trial is retained
separately. The final real-cut retry loads BTF without error, passes both
typed native pointers into the private implementation, and stops at atomic
compare-exchange. Both remain unaccepted.

This changes metadata at its IR origin, not instructions or call structure.
Private functions remain visible and are checked with their actual callers.
The exported native ABI, source operations, loop checkpoint and re-entry
remain present. Layout alone never grants an enclosing container pointer,
allocation bounds, write authority or pointer trust.

## Validation and census

The [C++ regression](../../tools/componentizer/plan/test_loop_step_types.cpp)
reads actual LLVM bitcode and emitted BTF through LLVM and libbpf APIs. It
checks local linkage, argument count, pointer kinds, parameter names,
retained scopes, exact parameter type nodes and the continuation value.
The prior producer fails on the actual cuts' global debug linkage. The
intermediate producer fails on the recovered parameter type-node mismatch.
Both final real-cut modules pass.

The [route differential](../../tools/componentizer/plan/test_loop_route_entry.py)
adds a function-scoped recovered-pointer metadata fixture using LLVM APIs.
All 6,000 native cases pass across typed and published void, scalar-result
and signed-result entries, retaining prelude-once and final-only results.
The ordinary/effectful-caller and by-value refusal cases pass. These are host
diagnostics, not kernel execution claims.

A fresh full rebuild of the original pinned
`/workspaces/canonical/20261004-f696333e3/` cut emits **784/1,031** objects;
stock ordinary FENTRY loads accept **9**, with classes **(a)/(b)/(c)
24/17/734**. The 205 codegen, 40 entry and two lowering failures, all
admission verdicts and terminal diagnostics match the recorded control.
This frozen original recipe produces no resumable implementations, so this
replay is a regression census, not evidence that it exercised the new scope
rule. It used the first scope-repair producer before the final signature
remap; the affected path is absent in all 784 objects.

The full authorized newer
`/workspaces/canonical/20261005-c775e673d/` replay emits **747/1,009** and
accepts **19**, unchanged from R's recorded matching-image control. Classes
move **74/46/608 → 72/46/610**, exactly the two whole-record rejections
above. All other verdicts and terminal diagnostics match. There are 178
codegen, 71 entry, 11 extraction and two lowering failures in both recipes.
The focused control/candidate pairs have identical executable sections;
final BTF is accepted by libbpf and describes the private two-argument
implementations. Atomic opcode diagnostics remain class (c); the logs do
not establish a more specific cause.

The [complete comparison](btf-step-scopes-20261005.tsv) contains every root
in both cuts, including compiler failures. The compiler and stock runtime are LLVM 18.1.3 / Linux 7.1.8;
native BTF is read through libbpf's C API. The newer producer is R's frozen
`e89cec600f66895a3973398c1872b7b0ce537cba` C++ pipeline with only the final
loop-step metadata repair. Its actual authority-image SHA-256 is
`182a3e9a3359f254540456d05a26ae58e734f57cd43dcca5b6182046cf1e08d5`.
The original runtime image SHA-256 is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
that image lacks the newer L1 component load flag, so its final run uses
ordinary FENTRY and installs no bindings.

The newer replay uses R's frozen C++ producer and recorded source-local
callback address table. The first incomplete-table build is archived apart;
48 callbacks stopped at missing native addresses and that build is not the
paired census. No generator is called to recreate a comparison. Canonical
source image/BTF and the actual generated-authority runtime image/BTF are
kept distinct, as in R's recipe.

The original 30 invalid-form fixes remain at LLVM IR origins. Form audits
read the actual emitted objects for indirect callx, reserved registers and
terminal forms. All 784 original published entries and all 747 newer
published entries end in exits. The audits inspect 2,893 and 2,213 functions respectively. A private
function may jump to its own return block or end in a call to a native kfunc
registered `KF_NORETURN`. The newer image has 80 valid KOperation sidecars;
their packed payload is metadata, not a reserved-register operand. No final
instruction is added to an object.

An attempted generic LLVM unreachable-to-return rule was rejected and fully
reverted. It rebuilt 39 of 82 affected newer roots and left the other 43 at
unchanged compiler failures. The real stock KVM census remained 747/19 but
classes became 71/45/612, with 20 new `unreachable insn` failures. The actual
runtime ELF's BTF-ID set8 entries register the terminal kfunc with
`KF_NORETURN` (131072), so the original final call is valid; adding a return
after it is incorrect. `terminal-*` transcripts, the rejected source/patch
and the read-only LLVM/ELF/libbpf diagnostics are preserved separately.
There is no shipped ABI-pass change and no original-cut terminal-trial load.

A real KVM composed run binds all **19** newer admitted functions,
exercises **17**, and runs **16** without native fallback. It records
**2,868 compiled calls** and **17 fallbacks**, all for `sigaction_compat_abi`;
`kernfs_active` and `tracefs_d_revalidate` are uncalled. BusyBox stdout equals
the native control, first divergence is -1, and the guest exits successfully.
The 19 composed objects are unchanged by the rejected trial and match the
restored final snapshot. Admission alone is not execution; the original
ordinary FENTRY census makes no composed claim. Relative to R's recorded
16 clean functions, **V composed gain is zero**.

## Evidence and disk

Raw evidence is `results/v-btf-intrinsic-params-20261005.tar.gz`. It contains
the frozen C++ sources/plugins, recipes, source hashes, both stock KVM
transcripts, per-function census and form audits, and the host regressions.
The cited focused bitcode captures are `4958-codegen-final.bc` and
`5010-codegen-final.bc` (control), `4958-final.bc` and `5010-final.bc`
(final), `4958-before-signature-remap.bc` and `5010-before-signature-remap.bc`
(intermediate graph mismatch), and `4958-candidate-final.bc` and
`5010-candidate-final.bc` (rejected initial BTF trial).
They locate the observed type loss at the IR origin. Full source IR and
images stay in canonical inputs; original cut inputs are referenced by their
recorded hashes in `results/v-btf-parameter-20261005.tar.xz`.

Current immutable cuts are hardlinked into one active build root rather than
copied. Consumed original source copies are removed, large completed logs
compressed, and completed intermediate results compressed before the next
build. Three initially hardlinked output snapshots were overwritten by a trial
rebuild. They were rebuilt with the frozen final recipe and all three match
their pre-trial SHA-256 exactly. The restored 747-object snapshot matches
all pre-trial hashes; the raw repair and restoration checks record this.
Final archive verification and owned-output cleanup are recorded.

The completed archive is **388,060,465 bytes**, SHA-256
`70e7a7a7c4e4bfcac1befb6da5cf70fc534a780baba5adfcc2d270a880a6364b`. All **66,648** archived files match
source hashes and gzip CRC verification passes. Expanded results and the
owned `.build/v-btf-intrinsic-params` root were removed after verification;
`results/v-btf-intrinsic-params-20261005-archive-check.json` records cleanup.

**End counts: original 784 compiled / 9 accepted, (a)/(b)/(c) 24/17/734;
authorized c775 747 compiled / 19 accepted, classes 72/46/610;
16 clean composed, V composed gain 0.**
