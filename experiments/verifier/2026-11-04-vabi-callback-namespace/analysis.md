# Exact callback data objects across BTF namespaces

## Question and repair

Can an own-body typed callback consume an already trusted source object
when its formal prototype is in program BTF and the object is in kernel BTF?
The preceding focused check rejected a task_struct pointer as a different
task_struct pointer. Its two valid producer callers now load.

Extend the existing verifier argument matcher only for a bare callback
prototype: sentinel function ID, no Native declaration, no Native-call
route and no strict kfunc type requirement. Require an exact constant
zero object offset and reuse cell_layout for the complete passed record.
Equal type names or byte sizes alone do not match. Member names, offsets,
bitfields, arrays, scalar encodings, qualifiers and nominal pointer targets
retain the existing common comparison. Unrelated pointee objects are not
recursively treated as storage in the passed record.

This is eleven added verifier lines, using the existing matcher rather
than adding a second one. No register type, BTF identity, trust, NULL,
lifetime, field permission, typed-store rule, target set, Native effect or
publication fact changes. Registered kfuncs and direct Native declarations
retain their existing matching. There is no new instruction on an ordinary
Linux call path. The rule covers all instances of this callback boundary;
there is no production function/type-name rule or annotation. Scope is C:
own-body indirect calls and callbacks passed to direct callees. No callee
target chain, T or variadic work is included.

## Paired measurements

E9 completed first: sample verified **3 -> 3 / 250**, no newly verified or
lost functions. All 271 configured loads per arm have receipts. The sample
remains 211 trusted and 36 pipeline failures; its seven callx target
refusals remain. Of the extra 25 targets, 21 remain trusted and four remain
absent. Emitted objects are identical.

Then replay the entire established C cohort: 212 original unsized callback
argument roots plus 98 original callx target roots. All 620 canonical
attempts have fresh receipts, including pipeline failures.

| Fixed 310-root result | Before | After |
| --- | ---: | ---: |
| Deciding typed-record mismatch | 0 | 0 |
| Callx target refusal | 73 | 73 |
| Pointer-bearing-record buffer refusal | 4 | 4 |
| verified | 7 | 7 |
| trusted | 268 | 268 |
| pipeline_bug | 35 | 35 |
| native | 0 | 0 |

**Newly verified: 0; lost verified: 0.** The focused two caller loads are
synthetic controls and add no Linux definitions to this count. There was
no deciding record mismatch in this fixed cohort before the repair, so
this is a focused C correctness fix, not a cohort refusal reduction or an
M2 verified-share gain. All 310 whole objects and executable section sets
are identical between kernel arms.

No first barrier category changes. Remaining deciding categories include
120 Native call contracts, 73 callback targets, 50 pointer-provenance
failures, seven BTF prototypes, six ownership failures and four field
authority failures; the full distribution and per-root receipts are in
config.json and results.csv. Clearing a focused type check does not prove
those earlier barriers cleared.

## Focused unit, load and execution checks

The existing host harness passes its 351 context-protocol parity controls
and 11 added object-layout controls. Those cover exact cross-namespace
objects and mismatches in root names, member names/offsets, nominal pointer
targets, member qualifiers, scalar encoding, union kind, array extent,
forward declarations and bitfields. No new host pytest item is added.

Three final KVM passes supply **90 load controls**: 48 Native-entry,
12 original compiled-owner caller and 30 data-caller controls. The two
valid current-task producers fail the preceding kernel's identity check
and load on the candidate kernel. Scalar address 1, NULL data and an
incompatible callback remain rejected. A same-name/same-size task record
with mismatched plain-char signedness still fails on the candidate,
showing that the new match is not a name/size shortcut.

The source Linux build uses -funsigned-char. The matching positive fixture
uses that flag; the negative retains the mismatched default signed-char
record. No production matcher exception was added. An initial expectation
that the two valid ordinary program loads would still return EOPNOTSUPP
was wrong; their actual load success is retained and the final expectation
was corrected. Native-entry controls still retain EOPNOTSUPP without a
terminating diagnostic where expected. This does not identify a specific
publication failure or establish successful component publication.

Only the original accepted NULL/early-return fixture executes: **768**
synthetic runs over the three final passes, retaining zero/17 results.
New data callers remain load-only. No Native callback executes and no
program attaches. The earlier failed expectation run remains separate in
raw results and adds no measurement credit.

## Setup and limits

Compiler and SDK are captured from committed main 07390a26304c52ee4cb982d985590a2db19cd044.
Both arms use that same freshly built frontend and unchanged retained
modified LLVM 18 BPF backend. Original Native49 load IR, provider objects,
binding preparation and the verified-then-trusted loader route remain.

Kernel base is b14c38b30d099a7c3ff996fab1f9483f1c9dbe79, with the recorded common shared-source
overlay. The baseline uses current shared kernel source and the established
E9 custom BTF encoder/completer; both images describe 3436 original storage
views. The candidate verifier is compiled from captured baseline preprocessing
plus this one comparison, isolating peer edits made during the run. Kbuild
also regenerates its normal version timestamp. Diagnostic ablation and PLT
are disabled in both configurations. The root checkout subsequently advanced;
these are pinned, paired mechanism results, not a fresh whole Native49 build
or a claim that every current-main mechanism is complete.

Config.json names images, BTF, source captures, recipes and raw receipts.
The reusable images and inputs remain under /workspaces/vabi-inputs/callback-namespace-2026-11-04.
Rebuilding a historical image requires its recorded source base and overlay;
running an old build recipe against a later source tree is not that rebuild.
No tools.eval measure, full make test or whole BPF-image build was run.

An inherited link command briefly replaced an older owned VABI baseline
binary. The new binary was moved to this run; the old named producer was
restored from two retained byte-identical preceding producer copies.
All 66 historical executable section sets reproduce. Prepared-object
metadata differs from fresh emission because of its later pool/import
preparation; no byte-identical whole-object restoration claim is made.
No peer artifact changed. The exact output argument is now set explicitly.

Cleanup reclaimed **4268584960 allocated bytes**:
207360000 from duplicate immutable owned inputs,
preserving named paths, and 4061224960 from finished
owned scratch. No owned job remains. No peer scratch was removed.

The fixed cohort's target count does not fall here. Next, change C mechanism
to original callback binding/writer protocols for the remaining 73 direct
callx target refusals. T is finished and stays out of scope.
