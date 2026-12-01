# Unified cohort orchestration

`unified_cohort.py` launches compiler tools and records their outcomes. The
product path contains no Python source/IR/ELF generator or post-codegen repair.
The kernel/compiler split is [design.md](../docs/design.md#kernel-versus-toolchain).

## Compiler interface

A JSON configuration supplies:

- `input`: pinned whole-kernel LLVM bitcode.
- `cohort`: TSV with a `function` column from the published canonical pin.
- `btf`: the matching native ELF/BTF.
- `splitter`, `native_addresses`, `native_btf_functions`: U's C++ native cut
  executable and its matching-image inputs; optional `split_args` adds its
  documented flags. The driver joins the C++ inventory to cohort names and
  passes selected numeric IDs back to that executable.
- Optional `cut_authority` and required `program_type` (`SYSCALL`, `TRACING` or
  `RAW_TRACEPOINT`) make a provisional cut, run U's C++ BTF authority tool,
  then re-cut with its permitted native imports. `prepare_unified.py
  --build-cut-authority --program-type RAW_TRACEPOINT` builds both the
  splitter and authority tool from one pinned C++ revision. Optional
  `field_ownership` makes the same C++ tool emit per-program field files from
  the final cut; the guest receives their directory as `UNIFIED_FIELD_DECLS`.
  `run_native_round.py` passes the C++ generated syscall or tracing import
  include to normal Kbuild, resolves authority again against the instrumented
  image and rebuilds if that include changes. Tracing authority also consumes
  the C++ non-sleeping inventory. Unavailable imports remain counted at
  extraction; generated registration does not bypass effect/lifetime rules.
  `runtime_btf`, when present, supplies authority and field declarations;
  `btf` stays the frozen source ABI. Bootstrap extraction has no runtime BTF
  and uses the source image. Six host orchestration tests cover this split
  and failed-guest reporting; they make no verifier or execution claim.
  `prepare_unified.py --build-cut-authority --keep-native-cut` sets
  `filter_native_authority: false`: emit the same conservative authority table
  but keep every native-cut unit for codegen and stock-verifier loading. This
  avoids discarding roots before the verifier sees their real executable form.
  It does not grant calls omitted from the image's registered kfunc table.
  The raw tracepoint hook has no generated native kfunc set, so its authority
  report retains source bodies for those calls.
- `prepare_unified.py --build-btf-tools` builds that same splitter and BTF
  inventory executable without enabling the provisional authority re-cut.
  The completed a306 round used this inventory-only mode. The authority
  re-cut is explicit: it can reduce compiler coverage by retaining otherwise
  unavailable callee bodies. Every selected root stays in the outcome table;
  report that extraction barrier as well as measured admissions and execution.
- Optional `provider_coverage` (with `cut_authority`) points to a prior
  coverage TSV or direct guest verdict table. A guest
  `verified=pass` implies a built object. After the native authority cut,
  the C++ tool emits exact-name provider targets for roots with emitted
  units; the splitter recuts those edges as compiled exports.
  These are callee-name hints: the splitter retains bodies from the current
  source module, never prior ELF or bitcode. The resulting units require fresh
  BPF codegen and stock verification on the current image. A prior admission
  does not establish admission or execution of this form, even on the same
  image. `run_native_round.py --provider-coverage STOCK.tsv` runs this form
  through the same full stage report, all-object admission and composition.
  After a complete native round, its all-object stock table is retained as
  `previous-stock-loads.tsv` in the work directory. The next round with an
  authority tool uses it by default, unless the recipe or command supplies
  explicit coverage. The seed is copied into that round's raw output before
  extraction. These names select current-source callee bodies only: every
  final object is rebuilt, stock-checked and substituted on the matching image.
  Generated snapshots set `provider_seed_snapshot`; subsequent fresh rounds
  prefer the work directory's latest stock table for those recipes, even after
  the raw seed directory is archived. Explicit command coverage wins.
  New hints also reach the source recipe when resuming a native build. Cut
  reuse keeps its original hints; changing coverage requires fresh extraction.
  The provider-round convenience driver delegates to that command; use its
  `--native-build DIR` to reuse an instrumented image/BTF read-only, or omit
  it to perform the normal native build. Its
  optional control recipe/hash labels a paired comparison; it does not gate
  current-source compilation or transfer a prior verdict to generated code.
- `whole_steps`: optional LLVM plugin/pipeline invocations before the cut.
  The canonical recipe runs I's `ebpfos-indirect-candidates` on whole LTO so
  U's cut retains complete callback inventories. Temporary whole modules
  are deleted after extraction.
- `native_abi_plugin`: I's C++ `ebpfos-route-native-abi` pass. It emits native
  declarations from binary BTF; Clang lowers them into one ABI dictionary
  for the whole cohort. Optional `native_abi` supplies an existing dictionary
  instead, and `native_cflags` supplies matching native frontend options.
  `--phase abi` invokes only this compiler step.
- `entry_plugin`: I's C++ `ebpfos-route-entry` LLVM plugin. It receives
  `EBPFOS_ROUTE_BTF`, `EBPFOS_ROUTE_NATIVE_ABI` and
  `EBPFOS_ROUTE_SYMBOL`; its JSON supplies the real entry
  name and concrete entry failures. It rejects source/native ABI mismatches
  instead of guessing conversions. It emits the intact source ABI, including
  pointers, integer widths and aggregate ABI attributes.
- `lowering`: paths named `sections`, `machine`, and `lifter`. The driver
  runs U's early exception-table section pass, machine imports, full section
  selection, then P's MC instruction lifter and aggregate import lowering.
  This is the retained census sequence; early handling sets `U_SECTION_EARLY`
  only for that invocation. `kop_ids` supplies the matching image's two-column
  KOperation name/BTF-ID table to the C++ lifter. Build these plugins with
  `sh runtime/build_unified_lowering.sh .build/r-unified/lowering`.
- `steps`: ordered LLVM invocations, each with `stage` (`lower` or `link`),
  `plugins`, `passes`, and optional `args` and per-invocation `env`. These run
  after `lowering`. Workstream-owned C++ passes handle native
  imports, machine operations, types, authority and ABI lowering. `env` supplies
  their documented compiler inputs; Python does not analyze signatures.
- `entry_steps`: LLVM invocations immediately after native entry emission,
  before machine/loop lowering, with `plugins`, `passes`, optional `args` and
  per-invocation `env`. With `report: true`, the invocation's C++ JSON output
  supplies the executable entry name and binding metadata. The last such
  report is recorded as `<id>-program-entry.json` only after final C++ ABI
  validation and object emission succeed. Failed rebuilds remove stale reports.
  Python records compiler output; it does not derive signatures or contracts.
- `pre_entry_steps`: LLVM invocations on a temporary copy of each cut unit
  before entry emission, with the same `stage`, `plugins`, `passes`, `args`
  and `env` fields as `steps`. The prepared recipe runs V's
  `ebpfos-btf-types,verify` here and again after indirect dispatch, before
  private ABI lowering, using the matching `EBPFOS_TYPE_BTF`. This carries
  recovered native import types into LLVM's BTF emitter; the cut input stays
  intact even when recovery fails. Type descriptions do not grant pointer
  trust or verifier admission.
- Optional `opt`, `llc`, `llc_args`, `jobs` (at most four), compiler/extraction
  timeouts. Empty `steps` is useful for host fixtures, not a complete kernel
  lowering recipe.

A matching-image lowering configuration uses these compiler inputs (paths
are examples; the remaining `steps` supply I's linking and ABI passes):

```json
{
  "lowering": {
    "sections": ".build/r-unified/lowering/sections.so",
    "machine": ".build/r-unified/lowering/machine.so",
    "lifter": ".build/r-unified/lowering/lifter.so"
  },
  "kop_ids": "/workspaces/canonical/20261004-f696333e3/koperation-ids-complete.tsv",
  "env": {
    "U_SECTION_FEATURES": "/workspaces/canonical/20261004-f696333e3/feature-bits.tsv",
    "P_X86_TABLE": "/workspaces/canonical/20261004-f696333e3/p-source-table.tsv"
  }
}
```

`prepare_unified.py` defaults to `typed-export`: the executable entry plus its
stock tracing admission root. Choose `--entry-mode native` explicitly for a
compiler ABI diagnostic without an executable L1 root, or `slot` for the narrow
context interface. Native diagnostics carry no execution claim.

Preparation also builds a private native metadata LLVM plugin from the selected
committed revision. `--native-var-revision` selects a different committed
metadata revision when matching a canonical pin; `--pahole` selects its BTF
encoder. The recipe records `native_var_plugin` and optional `native_pahole`;
every native Kbuild invocation uses those selections, overriding inherited
shared-tool defaults. M2 observed the shared plugin changing between image and
IR links, so a round must keep its plugin fixed across authority convergence.
The frozen C++ snapshot also retains `route_debug.h` when that revision contains
it, carrying S's parameter names and NULL annotations into entry and binding
passes. Earlier committed recipes remain usable without that header.
It retains U/V's `koperation_result.h` in both include layouts used by the
lifter and BTF type pass, keeping their native result identities coupled.
Runtime preparation copies the executable image, ELF/BTF and symbol map into
`runtime-inputs/native-image/` under the shared build lock, and resolves runtime
metadata and guest commands from those copies. Reusing a producer's Kbuild
directory for a repin therefore cannot change an already prepared round.
Preparation snapshots the pin before compiling tools and prefers its immutable
cohort copy beside the image. The default native BTF-function inventory comes
from that same directory and is copied into the recipe. A repin during tool
compilation therefore cannot pair a new image with an earlier inventory.
The prepared `btf_tool` supplies actual-image inventory to the native round;
`--btf-tool` is an optional diagnostic override. This avoids selecting a stale
utility with a different command-line interface when resuming a round.
`compiler_revision` records the selected C++ revision in the recipe. Completed
build and report replays use that value for their revision label, so later SDK
directory reuse cannot relabel old objects. Earlier recipes fall back to the
SDK's `revision.txt`. The parent driver prints START/DONE phase log names;
DONE appears only after the child succeeds, and child failures still propagate.

Build the entry plugin with the retained C++ compiler build script. Build U's
splitter and BTF function inventory tool from their retained C++/C sources.
Reuse one work directory; compiler IR stays there, not under `results/`.

```sh
nice -n 10 python3 runtime/unified_cohort.py --config CONFIG.json \
  --work .build/r-unified --out results/r-unified-ROUND --phase extract
nice -n 10 python3 runtime/unified_cohort.py --config CONFIG.json \
  --work .build/r-unified --out results/r-unified-ROUND --phase build
```

The build emits exactly one object per successful function. It does not use
legacy probe admissions to select candidates and does not generate a second
route object. Per-function temporary IR is removed after codegen. Each worker
compresses its completed diagnostics of at least 1 MiB as `.log.gz`, including
failed entries and codegen, before it takes another function. This bounds
accumulated dumps even when an earlier function delays ordered reporting.
Bytes are preserved, and the original stays intact until gzip output has
closed and replaced its temporary file. Compression failures stop the build
with the original evidence retained. Smaller logs stay directly readable. Results
include `build.tsv`, `outcomes.tsv`, compiler logs and entry metadata JSON.
`compiler-config.json` records the effective recipe, including the native ABI
dictionary produced for that build. Native call-site compilation consumes
that dictionary and those C++ plugins.
After a complete native round, the driver archives its cut IR and ELF objects
as `unified/units.tar.gz` and `unified/objects.tar.gz` in the build directory.
GNU tar compares the completed archive with the originals before the expanded
copies are removed. Small cut tables remain available for reporting, and
`build-retention.json` records the archives. `--reuse-extraction` restores the
cut before recompilation; the guest loader restores ELF objects before load.
Report-only and reused-build rounds do not retire the producer's inputs.
`run_native_round.py --native-build PATH` reuses a matching completed native
Kbuild image, BTF and symbol map without rebuilding or modifying that directory.
It accepts either a Kbuild directory (`arch/x86/boot/bzImage`) or a published
pin variant (`image.bzImage`), each with `vmlinux` and `System.map`. Both are
copied under the shared build lock into the round's standard runtime layout.
Runtime preparation resolves source-local callback identities once in C++ and
records `native_identities` in the runtime recipe. Extraction and build share
that resolved address table. A new native snapshot clears this preparation
state and queries its live image again. The round retains the C++ table and
diagnostics with its raw output.
The producer must use the same frozen kernel source, cohort and native compiler
recipe. The runner resolves actual runtime IDs from that image, builds all cut
units once, loads every emitted object, and composes every admitted object.
Keep the executed image hash and producer commands with the raw evidence; the
source pin's uninstrumented image hash does not identify this guest.
`built` means BPF object emission only. Accepted, loaded, running, compiled-call
and fallback counts remain `null` until a real guest measures them.

`--phase inspect` is a host diagnostic: one invocation of the C++ entry pass
checks whole-source entry coverage without writing bitcode or generating BPF.
Its `entry_ready` count is never a compiled, admitted or execution count.

## Guest interface

`--phase round` sequences extract, build and run; it requires the guest
command before starting extraction. `--phase run` invokes the configured `guest_command` argument list, without a
shell. It receives `UNIFIED_OBJECTS`, `UNIFIED_BUILD_TABLE`, `UNIFIED_COHORT`, `UNIFIED_BTF`,
`UNIFIED_ENTRY_REPORTS`, `UNIFIED_COMPILER_CONFIG` and
`UNIFIED_OUT` and `UNIFIED_OUTCOMES`. S's runner must consume those exact objects, use the direct L1
entry, load every built candidate in the matching four-vCPU KVM guest and
compose all accepted candidates together. The native-round driver builds
the compiler-generated bindings and generic owner into the matching source
image, then loads and composes the same objects on that image. Configurations marked
`entry_mode: native` cannot enter the context guest: those objects preserve
the compiler ABI but are not callable L1 context programs. A round rejects
this mismatch before extraction.
The loader joins each built row's `id` to its C++ `<id>-program-entry.json`
under `UNIFIED_ENTRY_REPORTS`; native entry diagnostics remain separately
available as `<id>-entry.json`. Binding/argument/result decisions come from
the compiler reports and matching BTF, never a Python signature classifier.

An optional `report_command` receives the same environment after the
guest driver, including a failed or timed-out driver, and writes the measured
round report. The original guest error remains the round's error if reporting
also rejects incomplete evidence; both diagnostics stay in their logs.
M2's `record-unified-round.py --outcomes ... --guest-log ...` consumes the final
compiler outcomes plus the real guest log. S's runner must report stock load,
publication, installed entries, per-function compiled/fallback counters,
BusyBox output equality, and guest exit. Use its real console log as evidence;
the driver log is not a KVM execution result. Three host command tests in
`test_unified_guest.py` cover failed-driver reporting, preserving the guest's
first error and propagating a report failure after a successful driver. They
make no KVM or admission claim; raw results are in
`results/r-unified-failed-guest-report-20261005/host-tests.log`.

Host tests: `python3 runtime/test_unified.py`. They exercise the actual C++
entry pass and LLVM object emission, missing-source classification, absence of
admission/execution claims and temporary IR cleanup. Set
`UNIFIED_LOWERING_DIR` to the built plugin directory to reproduce the native
fentry rejection and verify its removal through actual BPF object emission.

## 2026-10-05 compiler integration

I's native declarations pass plus the native Clang frontend now produce one
ABI dictionary before the cohort is built. The whole-LTO callback inventory
runs before U's per-function native cut. All 1,031 units were extracted;
whole-source typed entry diagnostics report 991 compatible entries, 18 missing
BTF functions, 16 IPO argument-count changes, four parameter-type changes and
two result-type changes. The per-unit build adds two invalid source-bitcode
records to the entry failures. Raw baseline:
`results/r-unified-native-abi-20261005/`.

The baseline emitted **one BPF object**, with 524 link, 464 codegen and 42 entry
failures. Of the codegen failures, 386 reported `MCInst 26`. This is LLVM 18's
`FENTRY_CALL`, not an x86 instruction left inside the source body. Linux's
`fentry-call=true` attribute survived retargeting; the C++ lifter now removes
it alongside native CPU/patchable-entry attributes. This removes native
backend instrumentation, not function behavior. A matched `rw_verify_area`
diagnostic has no inline assembly in its final IR, fails direct BPF object
emission before that attribute removal, and succeeds afterwards. No assembly
or ELF repair is used.

The unified recipe also restores the census's early exception-table pass and
matching-image KOperation IDs. The census sequence is early sections, machine
imports, full sections, MC lifting/aggregate imports, then linking and BPF ABI
lowering. The retained old driver contains assembly repair; this driver never
invokes it. All code production remains in the C++ passes and native compiler.

The complete paired rerun emitted **369 BPF objects (+368)**:

| First outcome | Before | After |
|---|---:|---:|
| Built | 1 | 369 |
| Entry failure | 42 | 42 |
| Lowering failure | 0 | 2 |
| Link failure | 524 | 523 |
| Codegen failure | 464 | 95 |

`MCInst 26` failures fell **386 -> 0**: 362 of those functions now emit objects,
23 fail at another codegen diagnostic and one fails earlier in lowering.
There are no lost baseline objects. The two earlier machine-import failures
are invalid PHI predecessor lists in `fpu_clone` and `fpu_flush_thread` (one
previously stopped at link, the other at codegen). The 95 codegen failures
include 20 x86 register-constraint errors; the lifter still leaves unsupported
assembly forms. The native fentry fix does not resolve those forms.

I's indirect typed-fault change (`516db4ad`) is excluded from this paired run:
both arms use the same older indirect plugin. Its 523 remaining link failures
are the integer-status assumption, not a measurement of the current I pass.
The next combined round must use I's new pass. Accepted, loaded and execution
counts are still null; **369 emitted objects are not verifier admissions**.

Raw: `results/r-unified-fentry-20261005/` (large completed diagnostic logs
are compressed individually as `.log.gz`); reused IR/object work:
`.build/r-f696-route/unified/`. Six host orchestration tests pass, including a
native `-pg -mfentry` fixture that reproduces `MCInst 26` before lowering and
emits an object through the corrected sequence. The intermediate order-only
attempt was stopped after finding the fentry cause and is explicitly marked
incomplete at `results/r-unified-lowering-order-20261005/INCOMPLETE.md`.

At that compiler-only checkpoint, accepted, loaded, running, compiled-call
and fallback counts were unmeasured. The preceding diagnostic
redirection KVM measurement remains **31 composed / 29 exercised / 792 compiled
calls / zero fallbacks**, identical BusyBox output:
`results/r-native-object-route-20261005.tar.gz` (`final/console.log`). Those historical
counts and the retired probe census are not unified acceptance results.

## Preparing the C++ recipe

Preparation reads `experiments/m2-busybox-set/canonical.json` by default.
Image, IR, BTF, KOperation IDs, feature bits and libbpf paths come from that
manifest. It copies the cohort TSV into the compiler directory before the
round starts. `--canonical-manifest` selects another published pin;
`--canonical` is an explicit diagnostic directory override. A compiler rule
table can be supplied with `--p-table`; it contains assembly classifications,
not image-specific BTF IDs. The new de109 pin does not publish that table,
so this round explicitly uses the retained f696 compiler table.

The C++ `native_symbols.cpp` inventories the pin's `System.map`. It excludes
assembly constants and ambiguous names, retaining unique callable/storage
symbols, including zero-valued per-CPU storage. It never chooses one address
from conflicting definitions. All cut, dispatch and global-storage passes
consume this same inventory. No source, IR or ELF is parsed or rewritten by
the Python preparation driver.

`prepare_unified.py` copies complete committed C++ files and headers, builds
the plugins with LLVM and libbpf, and writes an orchestration configuration.
It does not interpret or transform source, IR or ELF. One revision is captured
before preparation so concurrent edits cannot mix compiler versions. The
splitter and native BTF inventory are supplied from their C++/C tools.

Entry modes are explicit:

- `native` (default) retains the 778-object compiler baseline.
- `slot` is the earlier narrow context/u32 diagnostic.
- `typed-export` invokes I's C++ `ebpfos-route-publish-entry` after native
  entry emission. Each object retains the actual `ebpfos_function_entry`
  and a separate `ebpfos_program` in `fentry/<native-function>`. Both exports
  and the license survive private ABI packing and dead-code elimination.
  Its import authority uses `TRACING`; the C++ authority tool and native-round
  Kbuild integration now support that selector.

For `typed-export`, the tracing program is solely the stock verifier's load
entry, loaded against its matching native BTF function and never attached.
Runtime invocation must select the verified typed export under S's native
lease API. The compiler's JSON supplies both names and the load parameters;
Python records those values without interpreting the signature. Preparation
also builds the C++ native binding pass for the matching kernel build. See
the [typed-export proposal](README.md#compiler-proposal-for-native-typed-exports)
and [S's implemented interface](README.md#implemented-btf-marshalling-interface-s).
`run_native_round.py` uses this implemented interface for the completed
native-bound rounds in [NATIVE-COHORT.md](NATIVE-COHORT.md).

The end-to-end `running` count requires installation, a positive per-function
compiled-call counter, zero native fallbacks and equal completed workload
output. A bound but uncalled function is `workload/not_exercised`; bound and
exercised totals are still reported separately. Replaying the archived 5ed
guest after this reporting correction retains **11 running / 12 bound /
12 exercised / 1,241 compiled calls / 17 fallbacks**; 48 report tests pass.

Completed guest decoding can be replayed with `run_unified_load.py
--replay-guest` and the original round arguments. It reads the saved QEMU
exit and raw transcript, preserving the original command and image hash;
it builds no initramfs and starts no VM. This repaired two RCU-printk
interruptions of base64 frames in the a306 round. Warnings remain in the
decoded log; recovered payloads must pass gzip CRC validation. Missing or
corrupt verdicts still remain pending. The original failed driver log is
retained. First-stage totals, including pending stages for checkpoints, are
written automatically as `report/first-stage-counts.json`.
The native-round driver also includes these totals and `first_divergence`
in its printed result and `round-summary.json`, covering the entire cohort.
Admission comes from the stock guest, separately from composition reloads.
`phase-timings.json` records elapsed seconds and completion for each invoked
phase, including shared-lock waiting. Completed phases also print their
duration; a failed phase retains its timing and original subprocess error.
Whole-source ABI discovery and entry inspection use the same shared build
lock as whole-source lowering and extraction.
After interrupted final-image extraction, `run_native_round.py
--reuse-native-build` resumes from the work directory's frozen
`source-config.json`, retaining the native build and bootstrap table. It
reruns image resolution and extraction; a changed generated authority include
still triggers normal Kbuild. `--report-only` remains a completed-evidence
replay with no build or boot.

The [completed a306 round](NATIVE-COHORT.md#completed-round-a306306fe-2026-10-05)
is **758 built / 17 admitted and bound / 15 exercised / 14 clean running**,
989 compiled calls, 17 fallbacks and identical BusyBox stdout in real
four-vCPU KVM. Its 49 reporting tests include interrupted-console recovery.

The [completed 260 round](NATIVE-COHORT.md#latest-completed-round-26081f95a-2026-10-05)
uses the generated tracing-import table: **143 built / 22 admitted and bound /
19 exercised / 18 clean running**, 6,629 compiled calls, 17 fallbacks and
identical BusyBox stdout in real four-vCPU KVM. All 991 selected roots remain
accounted for, including 812 unavailable imports at extraction (808 first
blocked by `write_ibpb`). This is a changed cohort/compiler/cut configuration,
not a paired gain over a306. Raw results are archived; the authority-image
selection regression is covered by five host orchestration tests.

The prepared recipe runs `ebpfos-native-globals,globaldce,verify` after
indirect lowering and before V's BTF recovery and private ABI/constant-table
lowering. Its matching-image symbol table and binary BTF come from the
existing compiler environment. The C++ pass imports live native storage
through `.ksyms`, retaining its source types; it does not replace mutable
kernel state with BPF initializer copies. Compiler-owned maps/counters and
licenses remain component storage. This step repairs ELF/BTF emission;
kernel symbol resolution and verifier authority are measured later.

```sh
nice -n 10 python3 runtime/prepare_unified.py \
  --build .build/r-f696-route/unified-current \
  --output .build/r-f696-route/unified/config-preserved.json \
  --entry-mode native \
  --splitter .build/r-f696-route/unified-tools/split \
  --native-btf-functions .build/r-f696-route/unified/native-btf-functions.txt
```

The recipe runs I's typed indirect dispatch and private ABI packing after the
section/machine/MC sequence. The driver always runs I's read-only
`ebpfos-route-validate-entry` on the final bitcode before its single codegen.
This catches the observed bug where private argument packing changed the
native-facing export. Its failures have a separate `entry_abi` stage. Eight
host tests pass; the seven-argument regression deliberately uses the old
packer and checks rejection before object emission.

S's current `ebpfos_component_call_slot(slot, role, context, u32 *result)`
invokes stock context programs. It cannot invoke the arbitrary native
signatures emitted by I's entry pass. The separate
`bpf_ebpfos_component_fault(s32)` import also needs an L1 implementation and
standard kfunc registration. The orchestration configuration leaves the
guest command unset until the typed entry and fault path exist; casting an
export into the context API would invalidate its contract.

## Combined native-entry build, 2026-10-05

The prepared C++ snapshot is `20556063` (LLVM 18.1.3). This combines I's
typed fault dispatch and preserved export ABI, R's native fentry removal,
and the committed MC KOperation changes. It is not an isolated R-rule
comparison. The same 1,031 pinned cut units and one work directory were reused.

| First outcome | Previous R round | Combined round |
|---|---:|---:|
| Built | 369 | **778** |
| Entry failure | 42 | 42 |
| Lowering failure | 2 | 2 |
| Link failure | 523 | **0** |
| Final export ABI failure | 0 | 0 |
| Codegen failure | 95 | 209 |

There are **416 newly emitted objects and seven lost objects**, a net **+409**.
All 523 former link failures advance: 416 build and 107 stop at codegen.
The seven losses expose previously packed native interfaces: six entries
need stack arguments and `timestamp_truncate` needs an aggregate return.
Preserving their actual native ABI makes those backend limitations explicit.
`MCInst 26` remains absent. The two lowering failures remain the invalid PHIs
in `fpu_clone` and `fpu_flush_thread`.

The 209 first codegen failures group as follows:

| Diagnostic class | Functions |
|---|---:|
| Inline assembly / register constraints | 79 |
| Unsupported builtin | 32 |
| Native import argument count | 29 |
| Native entry stack arguments | 23 |
| Stack size | 17 |
| Unimplemented backend opcode | 12 |
| Native result ABI | 11 |
| Branch range | 4 |
| Other (MCInst 1536; dynamic stack allocation) | 2 |

Raw: `results/r-unified-preserved-20261005/`, including `summary.json`,
`build.tsv`, `outcomes.tsv`, `comparison.json`, compiler recipe/revision,
and eight passing host tests. Large completed compiler logs are `.log.gz`;
the directory is 51 MiB. IR and objects remain under
`.build/r-f696-route/unified/`. R's obsolete kernel source/build trees for
the retired redirection route were removed.

No typed direct-entry cohort guest ran: **accepted, loaded, running,
compiled calls and fallbacks remain unmeasured**. Object emission is not
stock-verifier admission. The historical redirection result remains
**31 composed / 29 exercised / 792 compiled calls / zero fallbacks**, equal
BusyBox output; **composed count 31 -> 31**, with no new execution claim.

## Scalar slot entry integration

I's `689a3d81` adds C++ `ebpfos-route-slot-program` and native Kbuild bridges
for S's current context/`u32` entry. `entry_steps` runs that conversion after
the native entry pass, before section, instruction and loop lowering. Python
only launches LLVM. The converted object is the actual slot program, not a
probe followed by a separately generated route. Unsupported pointer arguments
and wide/aggregate results stop explicitly in the C++ conversion.

`entry_validation` supplies a C++ validator's `plugin` and `passes`. Native
mode defaults to `ebpfos-route-validate-entry,verify`; slot mode uses
`ebpfos-route-validate-slot,verify`. The latter checks the surviving published
context export, its native BTF role/prototype and scalar context contract.
This prevents the native validator's empty-metadata path from silently
accepting a deleted or altered context export.

P's loop pass now recognizes compiler-produced `ebpfos.route.context.entry`
metadata as an L1 boundary. Without that support the native-only recognition
skipped context entry re-entry. Context conversion runs first: checkpoint
lowering may erase the original root and retain its private continuation.
Four host integration tests cover actual scalar object emission, resumable
service retention, discarded-export rejection before codegen and explicit
wide-result rejection. Eight existing orchestration tests also pass. Raw:
`results/r-unified-slot-20261005/{slot-tests,orchestration-tests}.log`.

The preceding native-entry loop attempt was stopped when this real entry form
landed; `results/r-unified-loops-20261005/INCOMPLETE.md` marks its build prefix.
Latest completed cohort result remains **778 built / 209 codegen / 42 entry /
two lower**, with admission and execution unmeasured. The next executable round
must use the generalized slot form; native call-site installation still requires the
matching image compiled with I's native bridge and S's guest control path.

## Actual slot-form cohort, 2026-10-05

This diagnostic used `prepare_unified.py --entry-mode slot`. It builds I's C++
slot pass and P's iterator/step pass from one committed snapshot. Slot
conversion precedes section/MC lowering; loop lowering follows the lifter,
then linking and private ABI packing, final C++ slot validation and one BPF
codegen. `--entry-mode native` retains the native ABI baseline and is now
the default while S/I generalize the executable interface. Import
authority uses the actual `RAW_TRACEPOINT` hook; selecting syscall authority
for a slot entry is rejected before compiler preparation.

The compiler baseline remains the complete **778-object native ABI round**
in `results/r-unified-preserved-20261005/`; the 60-object context/u32 round
below is a narrower interface diagnostic. Preparation now records
`entry_mode` in its configuration, so the runner can reject an incompatible
native ABI build before dispatch. At C++ snapshot `8accc2a8`, the executable
pass still excludes pointer arguments and results wider than 32 bits.
S's generalized BTF marshaller requires the matching C++ context entry,
native call-site bindings and fault integration before the next cohort guest.
Nine host orchestration tests and four narrow-slot regressions pass against
the freshly prepared plugins; raw preparation/configuration and test results
are in `results/r-unified-native-handoff-20261005/`. This preparation is not
a new cohort build or a KVM measurement.
The entry-report handoff also passes these tests plus three host guest-command
tests; raw `results/r-unified-entry-reports-20261005/`. The scalar fixture
checks the actual C++ role/context/result report and stale-report removal.
This does not extend the committed pass's interface or change cohort counts.

## BTF recovery integration, 2026-10-05

The freshly prepared native recipe uses ten plugins from `bf682ddf`, including
V's committed BTF pass. Two host emission tests verify repaired import BTF in
the actual emitted object, unchanged instruction sections, and cut-input
preservation on recovery failure. Nine orchestration, four scalar-slot and
three guest-command tests also pass. Raw preparation/configuration and tests:
`results/r-unified-btf-integration-20261005/`. This is compiler integration,
not a new canonical build, verifier admission or KVM result. The full native
baseline remains 778 objects and generalized slot execution awaits S/I.

Snapshot `35d8dc9d`, LLVM 18.1.3, same 1,031 pinned cut units:

| First outcome | Functions |
|---|---:|
| Actual slot objects built | **60** |
| Non-scalar/pointer arguments | **669** |
| Wide/pointer/aggregate result | **224** |
| Other slot shape (two ABI arity; one BTF aggregate result) | 3 |
| Original native entry/IR failures | 42 |
| Codegen failure | 32 |
| Lowering failure | 1 |

The current slot interface supports 93 of these cut units; 60 emit objects,
32 fail codegen and `fpu_flush_thread` retains the invalid PHI failure.
Codegen classes: 23 asm/constraint, five native import argument counts,
one branch range, one opcode, one stack size and one other. One cohort root
uses the derived-bound iterator; no resumable-root increase is measured in
this cohort. The host regression separately verifies resumable service
retention in context form.

All 60 objects were emitted in the prior native ABI round. Its other 718
objects now stop at unsupported slot shapes: **778 native diagnostic objects
-> 60 actual slot objects (-718)** is an interface-format change, not a
paired optimizer regression or an admission count. Pointer/non-scalar
arguments are the largest actual-entry exclusion. No previous admission
list is used to select these attempts.

Raw `results/r-unified-slot-20261005/`: complete summary/build/outcomes,
shape comparison, compiler configuration/revision, eight orchestration and
four slot tests (the prepared plugins also pass all four), and compressed
compiler logs. It occupies 18 MiB. Only the 60 current objects remain under
`.build/r-f696-route/unified/objects/`; IR stays under `.build`.

**Accepted, loaded, running, exercised, compiled calls, fallbacks and BusyBox
output equality remain unmeasured for this direct-entry cohort.** The
matching image still needs the native Kbuild bridges and guest publication
control; ordinary dispatch faults also need the L1 fault service. The last
completed diagnostic KVM result remains **31 composed / 29 exercised /
792 compiled calls / zero fallbacks / identical output**, **31 -> 31**.

## Native typed export plus load entry, 2026-10-05

`prepare_unified.py --entry-mode typed-export` builds I's native export,
tracing publication and native binding passes from one committed snapshot.
The publication pass runs before section/MC lowering and P's loop passes;
V's type recovery runs before entry and before private ABI packing. The final
C++ native ABI validator checks the same typed export before one BPF codegen.
No deleted generator or ELF post-processing is invoked.

Snapshot `f0c2ba5e`, LLVM 18.1.3, same 1,031 retained canonical cut units:

| First compiler outcome | Native baseline | Typed export + load entry |
|---|---:|---:|
| Objects emitted | 778 | **784** |
| Entry failure | 42 | 40 |
| Lowering failure | 2 | 2 |
| Link or final ABI failure | 0 | 0 |
| Codegen failure | 209 | 205 |

There are six newly emitted objects and no losses: `arch_scale_freq_tick`,
`cputime_adjust`, `flush_thread`, `fpu_clone`, `fpu_flush_thread` and
`get_sigframe`. This combines C++ landings with the publication entry; it is
not an isolated R optimizer comparison. All 784 objects have compiler entry
reports. The largest codegen class is inline assembly/register constraints
(76); other classes are builtin 32, native import arity 29, native entry
stack arguments 23, stack size 17, opcode 12, result ABI 11, branch range four
and one `MCInst 1536`.

Host libbpf opening exposes the next first-stage failures across these exact
784 objects: **681** bad calls to the typed export outside `.text`, **68**
unrecognized native-global section relocations and **35** missing extern BTF
descriptions. None opens successfully with this frozen snapshot. These are
ELF-open diagnostics, not stock-verifier load attempts or guest measurements.
I's pending C++ `.text` placement fix addresses the largest class; the wide
result fixture reproduces its `-4005` control failure before that fix.

Raw `results/r-unified-typed-export-20261005/`: complete compiler outcomes,
comparison, compiler recipe/revision, program metadata, host-open table and
diagnostics. Finished large logs are individually compressed as `.log.gz`.
The 784 current objects remain in the reused `.build/r-f696-route/unified/`
work directory; retired R build outputs were removed.

S's native typed lease APIs/export selection and fault integration have not
landed. **Accepted, loaded, running, exercised, compiled calls, fallbacks and
output equality remain unmeasured for the unified cohort.** Native compiler
baseline **778 -> 784 (+6)** in the typed load form; historical diagnostic
composed count **31 -> 31**, with no new KVM execution claim.

## Standard subprogram text and live global imports, 2026-10-05

The next prepared snapshot is `46662a6d` (13 C++ plugins, LLVM 18.1.3).
It includes I's `.text` export placement (`fbf1d53a`), live native-global
import pass (`d02a7f66`) and V's committed pointer-kind preservation.
The driver reuses the same 1,031 cut units and emits each object's native
export and tracing load root together. No source/IR text recognition or
post-codegen repair is used.

Compiler outcomes are exactly unchanged: **784 built / 205 codegen / 40 entry /
two lower / zero link / zero final ABI failures**. The complete paired table
has no first-stage changes. Host libbpf opening changes **0 -> 784**, all with
exactly one load entry. The former 681 export-section, 68 native-global
relocation and 35 missing-extern-BTF first failures are absent. I's C audit
opens these actual objects without loading, rewriting or executing them.

Two R integration fixtures check the full compiler sequence: the 64-bit
result object now opens with libbpf, and a native-global fixture changes from
the observed `-4005` relocation failure to an extern `.ksyms` import that
opens. Its cut bitcode remains byte-identical. These are host format tests,
not stock-verifier admission or KVM execution.

Raw `results/r-unified-export-text-20261005/` contains complete compiler
outcomes, paired comparison, effective recipe/revision, program-entry JSON,
host-open table/summary and original diagnostics. Finished large logs are
`.log.gz`. Shared cut inputs stay in place because another workstream reads them.
The 784 exact ELF outputs are retained as a 217 MiB build archive; `tar -d`
compared it with the loose outputs before they were removed for disk space.
Restore them before any subsequent object audit or guest launch:

```sh
tar -xzf .build/r-f696-route/unified/objects.tar.gz -C .build/r-f696-route/unified
```

S's BTF marshalling interface has landed, but it is distinct from I's native
typed-export lease proposal. The corresponding `typed_enter`/`typed_exit`,
export selection and fault integration still do not exist in the pinned
kernel; I's context emitter remains the narrow scalar form. Calling this
tracing load root through S's context entry would discard its native result.
No compatible unified guest command is configured.

**Accepted, loaded, running, exercised, compiled calls, fallbacks and output
equality remain unmeasured.** This round moves object opening **0 -> 784** and
compiled count **784 -> 784**. The native ABI reference remains 778, and the
historical diagnostic composed count remains **31 -> 31**, with no new KVM
claim.

## Independent stock admission, 2026-10-05

`--phase admit` uses `load_command` independently of `guest_command`.
Preparation configures it for typed-export mode. `run_unified_load.py` boots
four-vCPU KVM with the exact completed objects and the retained C/libbpf
loader. It produces no code and installs no native call sites. The loader
uses ordinary stock FENTRY admission, without attach or a component flag.
This can measure admission on the canonical image before its replacement
runtime and native bindings are ready.

```sh
nice -n 10 python3 runtime/run_unified_load.py \
  --image /workspaces/canonical/20261004-f696333e3/image.bzImage \
  --libbpf /workspaces/canonical/20261004-f696333e3/libbpf-current-cc0b.a \
  --work .build/r-f696-route/admission \
  --build results/r-unified-export-text-20261005/build.tsv \
  --object-archive .build/r-f696-route/unified/objects.tar.gz \
  --out results/r-unified-stock-load-new
```

The complete standalone guest admitted **6/784**, matching M2's earlier
same-object run. First failures are **711 BTF resolutions / 67 verifier
rejections**. Resolution splits into 549 absent function imports, 158 absent
variable imports and four prototype mismatches. The largest verifier cluster
is 42 accesses beyond typed container bounds. All original diagnostics remain
in `results/r-unified-stock-load-20261005/first-successful-load.log`; its full
paired table is `stock-loads.tsv`, clusters are `verified-load-summary.json`.
The pinned guest reports the typed lease absent. The native BusyBox control
outputs match; **zero functions were bound or ran compiled**, with zero
bound-route calls/fallbacks. This is not a composed-output proof or a count
of all ordinary native calls.

The run also exposed two harness defects: `ioperm` is absent on the minimal
canonical kernel, and a copied dynamic loader needs its executable mode.
The retained runner uses canonical reboot shutdown and preserves file modes.
After the completed standalone run, an invocation through `--phase admit`
returned QEMU status zero with an incomplete console (last case 13756).
Its cause is unestablished. The three distinct failure sequence is recorded
in STATUS.md; retries stop here. The partial log does not replace the earlier
complete evidence. S/I's lease integration has since landed, and M2 is
preparing its matching image. Further substitution requires that image and
compiler-installed native bindings.

Movement: compiled **784 -> 784**, stock admission previously unknown ->
**six**, no increase against M2's six. Unified composed count **0**; historical
redirection diagnostic count **31** is unchanged and is a different route.

## Instrumented native image handoff

After `build_native_cohort.py` finishes, refresh compiler inputs from its
actual executable image before extracting/building the cohort:

```sh
nice -n 10 python3 runtime/prepare_native_runtime.py \
  --config .build/r-ROUND/config.json \
  --native-build .build/r-ROUND/native/kernel-build \
  --btf-tool .build/r-ROUND/compiler/cut-authority \
  --metadata .build/r-ROUND/runtime-inputs \
  --output .build/r-ROUND/runtime-config.json
```

Use the resulting configuration for `unified_cohort.py`. This helper invokes
C++ native-symbol/BTF tools and the retained C/libbpf KOperation inventory.
It preserves the frozen source ABI and source role, while replacing runtime
BTF, addresses and KOperation IDs with those from the native binding image.
Using the uninstrumented source image's numeric IDs for that image produced
wrong operation bindings; this refresh fixes an observed mismatch.

The completed c58 round uses all 743 emitted objects for stock admission,
then reloads and binds every one of the ten admissions without rebuilding its
ELF. Its four-vCPU KVM result is **10 running / 10 exercised / 977 compiled
calls / zero fallbacks / identical BusyBox stdout**. Per-function counters,
first-stage clusters and the exact executed image are documented in
[NATIVE-COHORT.md](NATIVE-COHORT.md). Earlier sections describe historical
rounds and do not replace this measurement.

## One native-bound round command

A prepared typed-export configuration can now drive the complete round:

```sh
nice -n 10 python3 runtime/run_native_round.py \
  --config .build/r-ROUND/config.json --work .build/r-ROUND \
  --out results/r-unified-ROUND --btf-tool .build/r-ROUND/compiler/cut-authority
```

The command invokes native ABI emission, normal native Kbuild with the C++
entry/binding/registry passes, runtime metadata refresh, full cohort cut and
BPF build, all-object stock admission, then exact-object composition and
reporting. Native source configuration and runtime configuration are retained
separately under the reused work directory. `round-summary.json` records the
all-object load-attempt count as well as the admitted-object reload and
composition counts. The report retains every root's first end-to-end stage.
Python invokes compiler and loader commands; it derives no signature or code.

When resuming with `--reuse-native-build`, both C++ context wrapper definitions
and their kfunc registrations participate in native-image convergence. A
context-only change rebuilds the image with both generated includes even when
the ordinary import list is unchanged. This fixes a resume path that silently
omitted context registrations; Python still only compares and passes files.

For a completed cut on the same frozen source and native image, add
`--reuse-extraction` together with `--native-build` or `--reuse-native-build`.
The driver refreshes executable metadata, runs the C++ context discovery phase,
then rebuilds every final object and performs fresh stock admission and
composition. It reuses neither previous admission nor previous BPF objects.
The authority tool must support the current `--effect-btf` interface. The
standalone metadata phase is `unified_cohort.py --phase context`.

After compilation completes, `run_native_round.py --reuse-build <build-results>`
skips native/BPF compilation and metadata generation. It uses that directory's
recorded compiler recipe, complete cohort table and compiler-emitted entry
reports, then freshly stock-loads every built object and composes every admission.
Choose a different `--out` directory to retain the earlier guest diagnostics.
`--work` still names the original variant, including its objects or object
archive and cut tables. A partial or duplicate-root build table is rejected;
it cannot stand in for a completed cohort after a container interruption.
Reused guest scratch lives beside that variant in `reuse-<out-name>/`, so
retiring the source variant preserves the new guest's initramfs and files.

The KVM runner holds `/workspaces/.agent-state/locks/kvm.lock` through
`flock(2)` during each four-vCPU, 2 GiB guest. The native builder holds
`kernel-build.lock` across its normal Kbuild commands. These locks interoperate
with the maintainer's `flock` commands; the guest timeout starts after acquiring
the lock. The BPF recipe uses at most four compile workers.

The parent orchestration waits for the guest driver without a separate deadline.
`guest_timeout` is passed as `UNIFIED_GUEST_TIMEOUT` to the load runner and as
`--guest-timeout` to composition (default 900 seconds). The runner applies it
to QEMU after acquiring the lock. This avoids terminating a queued driver or
leaving QEMU running after its parent was timed out.

Context effect declarations come from the frozen source BTF. Instrumentation
and pahole can drop those tags from the executable BTF. C++ `cut-authority`
therefore receives both images through `--effect-btf`, reads source annotations,
and validates native prototypes against the executed image before emitting
wrapper definitions and registrations. Runtime IDs and addresses still come
from the executed image. The 9acf diagnostic found zero pairs from executable
BTF alone and two pairs with source effects and matching native prototypes.

The composed C driver reports the compiled and fallback counters it actually
reads. It omits the executed-call denominator and native-import count because
this runner does not collect them; the reporter preserves absent counters as
unknown instead of inventing zero.

If reporting fails after both guests complete, repeat the same command with
`--report-only`. It reads the saved effective compiler recipe, stock verdicts
and composed console; it skips ABI emission, native/BPF builds and both boots.
The 5ed completed-log replay reproduces 730 built / 12 admitted / 12 bound /
11 clean running / 1,241 compiled calls / 17 fallbacks. This is a report replay,
not a new execution measurement.
