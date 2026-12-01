# Global variable BTF image handoff

Completed workstream evidence is now archived losslessly in
`results/i-global-var-btf-20261005.tar.gz` (69 files, about 11 MiB).
The `results/i-global-var-btf-20261005/...` paths below identify members of
that archive; extracted copies and obsolete owned builds have been removed.
R's stock and composed evidence is maintained separately by workstream R.

The canonical and native typed-binding builders now use
`scripts/pahole-globals.sh`, which adds upstream pahole's `global_var` feature
to normal Kbuild flags. `scripts/build-pahole-globals.sh` builds dwarves v1.31
(`1f2805b6eef104df3125143c949b391f6122e5b9`) and the repo's generic ELF-storage
and duplicate-placement encoder fix. Types come from DWARF; a VAR must match
an actual ELF object by section, address and size, with exact names for globals
and unique storage identities for function-local statics. Assembly-only objects,
optimized stale types and ambiguous storage remain honest omissions.
No verifier rule, budget, native body, or BPF object is changed.

On a306's native debug image, unpatched upstream `global_var` emitted
9,392 VARs but six overlapping DATASEC placements. Stock BTF validation in
four-vCPU KVM rejected it at a duplicate `linux_banner` placement, `-EINVAL`.
The patched encoder emits **8,815 VARs versus 236 in the original image**,
zero overlaps, and **passes stock BTF_LOAD in four-vCPU KVM**. Raw evidence:
`results/i-global-var-btf-20261005/{upstream-kvm,checked-kvm}/`.
Reproduction:

```sh
scripts/build-pahole-globals.sh
scripts/pahole-globals.sh --btf_encode_detached=checked.btf \
  --btf_features=encode_force,var,float,enum64,decl_tag,type_tag,optimized_func,consistent_func,decl_tag_kfuncs \
  --lang_exclude=rust -j2 /path/to/native/vmlinux
sh archive/experiments/i-indirect/run-global-var-btf-kvm.sh /path/to/bzImage checked.btf results/btf-check
```

A binary-BTF diagnostic finds the previously missing first extern name for
**284 of R's 297 5ed rows**; 13 remain absent. This crosses source/runtime
snapshots and is a coverage diagnostic, not 284 verifier admissions or a
running delta. R's completed a306 native build records the wrapper in
`results/r-unified-a306-20261005/native/native-build-command.json`.

M2 published the matching-image **12cafedb2** pin in `561a0c96`: **1,004
BusyBox-executed functions / 110,667 calls**, **8,815 VARs**. Image, IR, maps,
BTF, actual feature bits and KOperation IDs are under
`/workspaces/canonical/20261005-12cafedb2/`; the trace is retained there.
R's completed matching-source a306 native round has **8,820 VARs** and records
the wrapper in its build command. Its compiler and runtime metadata were
frozen together. This frozen **1,020-function** round is separate from the
**1,004-function 12cafe** canonical pin.

A separate four-vCPU KVM diagnostic loads **all 730 unchanged 5ed objects**
on the a306 global-VAR runtime. First missing-variable failures fall
**297 -> 43**, clearing **254** rows past that barrier. Raw admissions stay
**12 -> 12**; no program is attached or executed. Old embedded KOperation
IDs belong to another image, so these admissions cannot establish semantic
coverage or authorize composition. Most cleared rows next encounter native
call permission, loader or verifier barriers. Raw evidence and the full
per-row comparison:
`results/i-global-var-btf-20261005/{compatibility-load,compatibility-summary.json,cleared-variable-rows.tsv,remaining-var-names.json}`.

The remaining 43 first variable failures span 19 names, including `jiffies`
(15), `phys_base` (7), `init_mm` (5), linker symbols and function-local static
storage. A missing or optimized-away DWARF allocation is not given a guessed
type or address. M2 independently measured the same **43** missing-variable
rows in the refreshed 12cafe unchanged-object control; that runtime has two
additional raw admissions and is also not a composed measurement.

Pending callback-naming experiments were reverted on the task switch. Their
completed host diagnostics and interrupted native build remain archived in
`results/i-native-btf-names-20261005.tar.gz`; no complete kernel or cohort
execution is claimed. The existing committed source/native address resolver
is included in R's new round. All **5,232** address-taken local definitions
resolve, adding **69** aliases, with **zero unavailable identities**. All 44
former address link failures clear link; **six emit BPF / 38 fail later
codegen**. The new compiler build has zero link failures. A separate libbpf
call-relocation failure remains at load time. Candidate inventory: **217
sites / 141 roots**, range **0..807**, median **15**, **15 static-call / 96
ops-field / 106 type-only sites**. No candidate is removed to evade an
unsupported ABI.

The new complete four-vCPU KVM round attempts all **758** emitted objects,
admits **17**, substitutes those exact **17** together, exercises **15** and
counts **14 clean-running** functions. BusyBox output matches native;
**989 compiled calls / 17 fallbacks**, all fallbacks in `sigaction_compat_abi`,
which is excluded from running. Two providers are unexercised. First missing
variable failures are **53**, versus **297** in 5ed. New first-stage compile
failures: **179 codegen / 70 entry / 11 extract / two lower**. The remaining
variable names are in `results/i-global-var-btf-20261005/a306-remaining-vars.json`.

R's serial log initially had two compressed frames interleaved with RCU
messages. M2 recovered both with valid gzip CRCs and retained the console
messages; R then completed composition. Independent I four-vCPU recaptures
of those exact objects confirm both rejections (`process_echoes` and
`vma_set_page_prot`), under `results/i-global-var-btf-20261005/recapture/`.
Full actual stock and composed logs are under
`results/r-unified-a306-20261005/`; the compact workstream summary, candidate and
44-address comparisons are under `results/i-global-var-btf-20261005/`.

Completed-round movement: **730 -> 758 compiled (+28), 12 -> 17 admitted
(+5), 12 -> 17 substituted (+5), 11 -> 14 clean running (+3)**. Source,
cohort (993 -> 1,020), compiler and runtime changed, so these are collective
pipeline totals, not an isolated causal gain from the BTF image fix. The
paired unchanged-object diagnostic remains **compiled +0 / admitted +0 /
running +0**, with missing-variable barriers **297 -> 43**. The five new
admissions previously failed container typing; none previously failed the
variable barrier. Product-path Python/regex added or restored: **0 / 0**.

The current M2 control uses `26081f95a` (991 traced functions), whose binary
BTF still contains **8,815 VARs**. It loads unchanged 5ed objects and retains
their old 44 address failures; it does not rebuild dispatch with the committed
native-identity resolver. R's fresh build has zero such failures. No additional
kernel or cohort rebuild was run for this cleanup. Measured movement for the
cleanup: **compiled +0 / admitted +0 / substituted +0 / clean running +0**;
the latest completed fresh round remains **758 / 17 / 17 / 14**.

The next encoder step includes function-local static storage under `global_var`:
**9,446 VARs / zero overlaps / stock BTF_LOAD success in four-vCPU KVM** on
260's debug ELF. Its unique storage names supply 12 of the 53 previously missing
first names in a306; 41 prior rows' names remain absent. This is metadata coverage
across snapshots, not a new load or composed result. The default cached encoder
is updated and the wrapper rebuilds it when the patch changes. M2/R: the next
native-image build now includes these objects; capture fresh BTF and operation
IDs, then rerun the unified producer before composition. Do not substitute the
detached diagnostic BTF for the running image's BTF. Raw:
`results/i-static-var-btf-20261005.tar.gz`. Main-metric movement for this step:
**compiled +0 / admitted +0 / substituted +0 / clean running +0**.
The new encoder's full-cohort admission and running result remains unmeasured;
these zero deltas mean no new functions are counted from the metadata diagnostic.

## Fresh matching-image round after scoped VAR emission

R completed the frozen **991-function 260** producer on its freshly built
native binding image. That image's binary BTF contains **9,452 VARs**; it uses
the committed `dc2288d2` encoder and fresh addresses, types and KOperation IDs.
M2 independently published the **c775e673d / 1,009-function** canonical image
with **9,446 VARs**. These are separate matching-image cohorts.

R's stock four-vCPU KVM load attempts all **143** emitted objects and admits
**22**. Its next KVM run reloads those same objects, binds all **22** together,
exercises **19**, and counts **18 clean running** functions. BusyBox stdout
matches native, first divergence is -1, with **6,629 compiled calls / 17
fallbacks**. `sigaction_compat_abi` has the fallbacks and is excluded; three
uncalled providers are excluded. Raw evidence is now archived by R in
`results/r-unified-260-20261005.tar.gz`; the running interface and full result
are documented in [runtime/NATIVE-COHORT.md](../../runtime/NATIVE-COHORT.md).

| First end-to-end stage | Functions |
| --- | ---: |
| extract | 812 |
| load | 118 |
| codegen | 18 |
| entry | 17 |
| resolve | 3 |
| lower | 1 |
| workload | 4 |
| clean running | 18 |

The three remaining first resolve failures are `calc_global_load` and
`calc_global_load_tick` (`jiffies`) and `vdso_fault` (`phys_base`). The observed
missing-variable cluster is **297 -> 53 -> 3**, but the last reduction is
mostly a change in the earlier frontier. Of a306's 53 missing-variable roots,
**42 now stop at extraction, six are absent, three still fail resolve, and
two reach verifier load**. Those two are `get_next_ino` and
`inode_init_always_gfp`: their scoped VARs now resolve, and their next stock
diagnostics are an atomic-add instruction and a field store respectively.
Neither is admitted. All twelve newly supplied first names are present in
the actual runtime BTF; ten associated roots are blocked at extraction.
The extraction import hubs are `write_ibpb` (808), `asm_load_gs_index` (two)
and `blake2s_compress_avx512` (two). No reduction in an import barrier is
counted as execution.

The typed dispatch inventory in this frozen 991 cohort is **216 sites / 140
roots**, candidate sizes **min 0 / median 15 / max 807**, with **15 static-call,
96 ops-field and 105 type-only sites**. The source module has 4,070 sites in
all. The compile has zero first link failures; the prior fresh a306 round
already established that all 44 former address-link roots cleared link.
This smaller producer cannot establish a new 44-root execution gain.

A diagnostic LLVM metadata prototype supplies a missing assembly scalar's
integer storage type, leaving `.text` byte-identical. Applied during per-file
compilation, however, it emits **two different BTF VAR/type records** for an
ordinary C global declared in one file and defined in another. It is **not
integrated**, and its temporary compiler and objects are removed after
archiving. No type is taken from the unrelated local DWARF variable named
`phys_base`; no allocation is invented for the zero-sized `jiffies` alias.
A future declaration-metadata pass needs whole-link definition information
before it can supply these missing types without conflicting records.

Compact comparison, candidate inventory, actual VAR names, prototype logs and
copies of both R guest consoles are in
`results/i-native-btf-followup-20261005.tar.gz`. Own obsolete builds and
extracted completed results are removed; disk use is about **79%**, with
production pahole and one small active BTF diagnostic directory retained.
No removed generator is restored or invoked; product-path Python/regex added
or removed in this measurement step: **0 / 0**.

Successive completed-round movement is **758 -> 143 compiled (-615),
17 -> 22 admitted (+5), 17 -> 22 substituted (+5), 14 -> 18 clean running
(+4)**. Cohort, import extraction/authority and compiler changed; this is a
collective pipeline result, not a paired causal effect of the BTF encoder.
The two roots specifically observed passing the new scoped-VAR barrier have
**admitted +0 / substituted +0 / clean running +0**.

## Whole-link scalar declarations

The rejected per-file prototype is now replaced by a C++ pass registered
**only at the full-LTO link's last extension point**. A C definition in the
whole IR keeps its original debug type. A live integer declaration missing
debug metadata receives its actual LLVM bit-storage type; opaque pointers,
aggregates, unused declarations and unsupported widths are not guessed.
For a C definition in a non-LTO ELF input, pahole preferentially uses that
definition's genuine type rather than retaining a conflicting storage type.
Every VAR still needs the exact final ELF object name, section, address and
allocation size. A zero-sized ordinary scalar alias may use an actual
same-section/same-address ELF object of exactly the declared width. It emits
a VAR name/type without a second overlapping DATASEC allocation; no extent is
invented. Per-CPU aliases and unbacked or undersized aliases remain rejected.

The canonical prepare/refresh and native typed-binding builders now set
`LD=scripts/lld-native-vars.sh`, which loads this pass through upstream LLD.
Compiler code is [native_var_debug.cpp](../../tools/componentizer/whole_kernel/native_var_debug.cpp);
the Python additions are tests and native-link diagnostic orchestration only.
No source/IR regular expressions or removed generators are used.

The completed c775 native link was replayed read-only into owned outputs,
including normal upstream objtool processing. Its native `.text` and complete
symbol map match the executed canonical image. The new debug ELF emits
**9,451 VARs versus 9,446 (+5), no removed names**: `phys_base`, `jiffies`,
`smpboot_control`, `initial_code`, `early_recursion_flag`. `jiffies` has a real
same-address eight-byte `jiffies_64` ELF backing object. Full stock BTF_LOAD
in **four-vCPU KVM succeeds: 59,183 types / ten DATASECs / zero overlaps**.
Four host metadata/semantic regressions and the two previous scoped-storage
regressions pass. In particular, the non-LTO definition keeps its signed C
type, while an opaque pointer, missing weak object and stale allocation size
stay omitted. Alias tests preserve a real scalar alias while rejecting an
undersized backing and a per-CPU alias. Native instructions are byte-identical
in the host fixture too.

Raw commands, inventories, source identities, tests and full stock KVM output
are archived in `results/i-whole-link-var-btf-20261005.tar.gz`. The large native
object/debug ELF, detached BTF and completed guest build are removed; only one
small production plugin cache and the existing production encoder remain.

M2/R handoff: rebuild/re-pin the image using the default wrappers, capture
its real BTF/addresses/operation IDs and rerun the unified cohort. The detached
diagnostic BTF must not replace an old image's import metadata. `phys_base`
and `jiffies` are now supplied by compiler code, but a program-level resolve/admission gain
on a new image remains **unmeasured**. In M2's latest c775 unchanged-object
control, scoped VARs move eleven rows from resolve to verifier rejection,
with **admitted +0 / running +0**; this control precedes the whole-link pass.

This metadata validation's main-metric movement is **compiled +0 / admitted
+0 / substituted +0 / clean running +0**. Latest completed matching-source
round remains **143 / 22 / 22 / 18**; the prior address-link cluster remains
cleared. Typed dispatch is unchanged (991-cohort: 216 sites, median 15,
max 807; 15 static / 96 ops-field / 105 type-only).

## Booted image and M2/R input handoff

Normal Kbuild with the committed default wrappers now boots kernel 6dffecb30
with **9,451 VARs / ten DATASECs / zero overlaps**, after its real BTF-ID
processing. All 143 unchanged retained R260 objects are attempted in a
four-vCPU/3-GiB stock guest. Compared with M2's same-kernel control, only three
first diagnostics change: `jiffies` resolves for `calc_global_load` and
`calc_global_load_tick`, and `phys_base` resolves for `vdso_fault`. Missing
variable BTF is **3 -> 0**, admitted **22 -> 22**. The next diagnostics are a
read-only store, KOperation registration and field store, respectively. Earlier
image IDs remain in these diagnostic objects; no providers are bound/executed.

M2-format inputs, prepared with its standard build/trace/feature/inventory/join
tools, are at **`/workspaces/canonical/20261005-6dff-i-globals/`**. The matching
lossless BusyBox trace contains **997 functions / 106,951 calls**, joined to
20,959 IR definitions. The directory's `canonical.json` names the boot image,
matching IR/map/BTF, symbols, fresh services/KOperation IDs and libbpf. Image
SHA256: `214fc8b8ae9671bf6df990b9e4be741ca93818655671ff6fead0fb76a640d302`.
This is a prepared input handoff; the existing published M2 manifest remains
unchanged. R must rebuild native bindings and components from these inputs
using the default LLD/pahole wrappers before composition. A matching-source
unified result for this pin is not yet measured.

R's completed c775/e89cec60 round is **747 compiled / 19 admitted and composed /
16 clean running**. It uses the preceding image, with 38 missing-variable
first failures: 18 `jiffies`, ten `phys_base`, five `init_mm` and five others.
The booted new image supplies the first names for 28 of these rows; later
admission and execution remain unknown. There are no compiler-link failures;
the unrelated `cputime_adjust` libbpf call relocation failure remains. The
44 former missing-address compiler failures stay cleared.

The failed M2 image was produced by an unpatched private encoder after patch
application silently skipped its archived source; it has six DATASEC overlaps.
It is not evidence against the committed scalar pass. The read-only inventory
probe diagnoses these actual overlaps, including duplicate `init_uts_ns`.
The native-link diagnostic also includes Kbuild's attributes/layout flags and
successful stock BTF loading after real `resolve_btfids` processing.

Raw controls, commands, guest evidence, matching-input manifest and candidate
inventories: **`results/i-embedded-var-btf-20261005.tar.gz`**. Large images/IR
remain only in the cited canonical directory; own completed builds/guests are
retired after archival. Six host regressions pass; product Python/regex added
or restored **0 / 0**. Candidate inventory for the new 997 roots is **216 sites /
140 roots, min 0 / median 15 / max 807**, 15 static / 96 ops / 105 type.

This image fix moves **compiled/admitted/composed/clean running +0/+0/+0/+0**
and paired diagnostic resolution **3 -> 0**. Successive completed R rounds
move **143/22/22/18 -> 747/19/19/16**; different cohort/compiler/authority
preclude attributing that movement to this encoder.

## Initialized flexible-array storage

The upstream encoder now emits a VAR for an initialized flexible-array object
whose real ELF allocation is larger than its nominal DWARF/BTF struct prefix.
It requires the exact name, section and address of an allocated STT_OBJECT, a
last zero-length array at the prefix end, integral tail elements and an extent
within the actual ELF section. The struct's genuine type stays unchanged;
only its DATASEC allocation records the real ELF size. Discarded allocations,
ambiguous statics, undersized objects and unbacked aliases remain omitted.

On the Step 36 native ELF, VARs move **9,451 -> 9,454**, with no removed names:

| Variable | BTF prefix bytes | ELF allocation bytes | Section |
| --- | ---: | ---: | --- |
| init_mm | 1,216 | 1,224 | .data |
| init_struct_pid | 128 | 144 | .data |
| bpf_empty_prog_array | 16 | 40 | .bss |

The default production encoder reproduces the exact detached BTF SHA256
loaded successfully by the stock kernel in **four-vCPU/2-GiB KVM**:
59,190 types, 9,454 VARs, ten DATASECs, zero overlaps, BTF_LOAD status zero.
This metadata probe attaches or executes no compiled providers.

The C++ native-global import pass also accepts an extended LLVM allocation
only when this exact VAR has one matching DATASEC extent and a valid flexible
tail. Its emitted import keeps the genuine prefix type. The old pass rejects
the positive fixture with `native_global_btf_storage_mismatch: extended`;
the fixed pass compiles it through BPF codegen. A different, shorter image
allocation remains rejected. Eight targeted metadata/semantic regressions and
the existing native-global import regression pass; product-path Python/regex
added or restored **0 / 0**.

R's in-progress 994-root `r-unified-6dff-20261005` round has already built its
native image with the default encoder: **61,910 types / 9,460 VARs / ten
DATASECs / zero overlaps**. Its actual embedded BTF includes all three
extended allocations. Image SHA256:
`fe1c96e094658c523ae17f3883a434447fa567cd4a10b4c72145873c7e09fbd1`.
That round's route plugin was built before this import change; a later round
must rebuild the plugin for units retaining extended LLVM definitions.
Program resolution and composition for that round are still **unmeasured**.

M2's separately published unchanged-747-object control already drops missing
variable first failures **38 -> 12**, with admitted **19 -> 19** and no
composition test. The newly supplied `init_mm` covers the first names of five
more c775 rows; later verifier/admission results remain unknown. Remaining
missing names include genuinely unallocated linker boundaries and globals
whose optimized ELF storage is smaller than their old C debug type; this
change does not invent their extent or replace their type.

Raw commands, identities, exact allocation inventories, regression logs and
stock guest console are archived in
**`results/i-flexible-var-btf-20261005.tar.gz`**. The experimental encoder,
detached BTF and completed guest are retired; only the production encoder,
small plugin cache and host fixtures remain. The original 44 missing-native-
address compiler failures remain cleared (`native_identity_summary` for the
active R image: 5,232 resolved / 69 renamed / zero unavailable).

Measured movement in this metadata step is **compiled +0 / admitted +0 /
composed +0 / clean running +0**; latest completed unified result remains
**747 / 19 / 19 / 16**. A fresh-image unified effect remains pending.

## LLVM-narrowed scalar definitions

The full-link C++ debug pass now describes scalar definitions whose optimized
LLVM storage is smaller than their original C integer. It accepts only one
non-fragmented debug record for an integer/boolean scalar up to 64 bits;
opaque pointers and aggregates keep their original descriptions. The emitted
unsigned bit-storage type has the actual LLVM allocation width. The source
value-reconstruction expression is removed from the storage description;
the native and component instructions that reconstruct that value are kept.
Pahole still requires the exact final ELF name, section, address and size.
Normal C definitions and assembly declarations retain the prior behavior.

The C++ import pass uses the actual runtime BTF for storage validation. When
that BTF records an integer of the actual LLVM allocation size, it replaces a
wider source scalar debug type with that matching storage type. Source ABI
and function signatures remain supplied by source BTF. This fixes the generic
cause observed for the one-byte `vmap_zone_size` and
`warn_setuid_and_fcaps_mixed.warned` allocations; their old wider C records
cannot truthfully describe those allocations as VARs. Actual-image emission
for these two globals remains **unmeasured**: R already retired its native
link intermediates, so the read-only replay could not start. No duplicate
kernel build was made.

Two host regressions test a multi-CU whole-LTO fixture whose unsigned-long
and function-local int state are each optimized to one byte. Native instructions and the
complete symbol map stay identical; both zero/nonzero C states execute
correctly. The two previously omitted VARs now have one-byte type/allocation.
The same optimized IR imports them as one-byte `.ksyms` globals and still
reconstructs both original C values in the host diagnostic. The genuine wider
source BTF contains no VARs; the matching runtime BTF supplies the storage.
Nine existing scalar, static, flexible-array and import regressions also pass.
The final fixture's complete BTF passes **stock BTF_LOAD in four-vCPU/2-GiB
KVM**: 20 types / two VARs / one DATASEC / zero overlaps / status zero.
No compiled BusyBox provider is bound or executed in that metadata probe.

Default builders already load this pass through upstream LLD. M2/R must build
the next actual image with it, keep that image's BTF/IDs and re-pin before
claiming a program-level resolution gain. R's completed fresh-image round uses
the preceding native pass and reports **751 compiled / 19 admitted / 19
composed / 16 clean running out of 994**. It has zero compiler-link failures;
this new narrowed-scalar image change is not part of those counts.
Typed indirect/static dispatch is unchanged. Product-path Python/regex added
or restored **0 / 0**; the new Python is host test orchestration only.

Raw tools, source-layout API diagnostic, native/IR semantics, failed replay
constraint, regression logs and stock guest console:
**`results/i-narrow-var-btf-20261005.tar.gz`**. Own completed host and guest
outputs are retired after archival. This metadata step's measured movement
is **compiled +0 / admitted +0 / composed +0 / clean running +0**; latest
completed unified counts are **751 / 19 / 19 / 16**.

## Completed fresh-image unified measurement

R's frozen 994-root `cabdff8f` compiler round, with native kernel **6dffecb30**
and the default global/scalar/flexible-array image tooling, is complete:
**751 compiled / 19 stock admitted / 19 composed / 17 exercised / 16 clean
running**. Both four-vCPU/3-GiB QEMU runs exit zero. BusyBox output equals
native, first divergence is -1, with 3,818 compiled calls and 17 counted
native fallbacks in the excluded signal provider; two providers are uncalled.
The actual image identity and raw stock/composed consoles are retained.

| First stage | Functions |
| --- | ---: |
| load | 725 |
| codegen | 160 |
| entry | 70 |
| running | 16 |
| extract | 11 |
| resolve | 6 |
| workload | 3 |
| lower | 2 |
| link | 1 |

Missing-variable first failures are **38 -> 6** against the preceding c775
round; all earlier `jiffies`, `phys_base` and `init_mm` failures in the shared
cohort pass resolution. Of the 38 preceding rows, 36 remain in the new cohort:
**31 reach the verifier and reject later, five still fail resolution**. Two
preceding rows are absent, and `pgd_alloc` newly exposes `init_top_pgt`. The
remaining six names are `__end_rodata`, `__per_cpu_start`,
`__start___ex_table`, `init_top_pgt`, `vmap_zone_size` and
`warn_setuid_and_fcaps_mixed.warned`. The last two have the narrowed scalar
cause fixed above, requiring a subsequent native image; the first three are
linker boundaries without allocated object storage, and `init_top_pgt` is
assembly-defined aggregate storage with no variable debug record. No extent
or pointee is invented for these names.

The preceding round's 29 first type-mismatch rows also disappear: 28 shared
rows now reject at load, and one is outside the new cohort. This movement
includes R's image/ABI work and is not solely the VAR encoder's effect.
The two cohorts differ (1,009 -> 994), as do compiler/source/authority inputs.
M2's independent unchanged-object control already isolated a **38 -> 12**
missing-variable reduction with admissions unchanged at 19.

All **44 former missing-native-address compiler link failures remain cleared**.
The full fresh build has zero compiler-link failures; the single reported
link row is the separate `cputime_adjust` libbpf call relocation failure.
Native identity discovery resolves **5,232 locals / 69 renamed / zero
unavailable**. Dispatch retains **216 sites / 140 roots, candidate sizes
min 0 / median 15 / max 807**, with 15 static / 96 ops / 105 type-only sites.
The 11 extraction failures are unresolved native import types, rather than
missing dispatch addresses; five name `__static_call_return`.

Completed raw R evidence and the per-root transition/candidate inventory are
also captured in `results/i-narrow-var-btf-20261005.tar.gz/unified/` before
R retires its files. Main-metric movement versus the preceding completed
round is **compiled +4 / admitted +0 / composed +0 / clean running +0**, to
**751 / 19 / 19 / 16**. The image tooling clears resolution barriers; later
verifier rejections prevent an end-to-end increase.


## Compound assembly storage (workstream I, current step)

The full-LTO native metadata pass now describes integer arrays and complete
integer-only records from the module's genuine debug types. A record must
match the actual LLVM allocation, member offsets and fields; conflicting
source descriptions and opaque pointers remain unsupported. This describes
LLVM storage after type merging, rather than guessing an erased C pointee.
The component import pass shares the same record lookup.

For an unsized array declaration, pahole completes the count from an exact
positive STT_OBJECT allocation at the same name, address and section. The
extent must contain whole elements and fit that section. It creates a new
array type without altering the shared incomplete source type. Zero-sized
objects, linker boundaries, undersized fixed arrays and fractional elements
are omitted. The importer completes its array metadata only from the matching
runtime BTF and exactly one DATASEC allocation of that extent.

A normal upstream Kbuild of dd9ff6c42 embeds **9,517 VARs / ten DATASECs /
zero overlaps**, up from M2's 9,512. Added allocations are init_top_pgt,
early_top_pgt, early_dynamic_pgts, real_mode_blob and real_mode_relocs.
init_top_pgt is an allocated 4,096-byte array. Full BTF passes stock BTF_LOAD
in real four-vCPU / 2-GiB KVM. The diagnostic full-LTO replay preserves the
entire native .text and System.map exactly. Thirteen host regressions pass.
No kernel implementation or verifier change and no product-path Python or
source/IR regex generation is added.

The first incomplete-array attempt admitted zero-size ELF objects into
DATASEC; the stock BTF loader rejected it. The positive-allocation fix and
regression landed before this validated image; the failed console is retained
alongside the successful boot in results/i-array-var-btf-20261005.tar.gz.
The paired 751-object stock control is complete: admitted 19 -> 19,
missing VAR four -> three against M2's dd9/0865 control; total resolve
five -> four. pgd_alloc now reaches native-call permission rejection. No
bindings are installed. The complete M2-format diagnostic pin is
/workspaces/canonical/20261005-dd9ff-i-arrays/: 1,062 roots / 119,085 events,
lossless and exactly joined to matching IR. M2's published manifest selects the new pin; the preceding 1,027-root pin
is archived. R should compile fresh entries against these matching inputs.
Actual services.tsv and koperation-ids.tsv must be used before composition.
The latest complete unified metric remains 751 / 19 / 19 / 16; established
compiled/admitted/composed/running movement this step is +0 / +0 / +0 / +0.


## Published array pin: completed unified execution

The 1,062-function array pin now completes the standard composed KVM round:
**791 compiled / 19 stock admitted and bound / 17 exercised / 16 clean
running**, native stdout equal, divergence -1. The actual instrumented native
image contains **9,523 VARs / ten DATASECs / zero overlaps**. All emitted
objects are attempted; the exact admitted objects are substituted together.

Missing-variable failures are **two**, both unallocated linker boundaries
`__end_rodata` and `__per_cpu_start`. On the **997 roots shared** with R's
preceding round, missing VAR **five -> two**: narrowed warning flag, narrowed
vmap_zone_size and completed init_top_pgt imports clear resolve, then fail
variable-argument/native-kfunc verification. No new admission follows those
three fixes. Two other old resolve roots are absent from the new trace.

Whole-round movement: **761 -> 791 compiled (+30), 18 -> 19 admitted and
bound (+1), 16 -> 16 clean running (+0)**; traced cohort **1,009 -> 1,062**.
Paired movement: **752 -> 752 compiled, 18 -> 17 admitted/bound, 16 -> 14
clean running**. `__x64_sys_rseq` now fails a real pt_regs member-boundary
check; kernfs_active is unexercised. Two newly traced roots run clean.
This records the observed regression and workload change, and assigns no
causal execution gain to the metadata change.

All 44 former missing-native-address roots clear link, then fail codegen;
full first-stage link failures zero. Dispatch: **235 sites / 149 roots**,
candidate sizes **0 / 15 / 807** (min/median/max), **19 static / 102 ops /
114 type**. Raw complete KVM and compiler evidence, paired outcomes and
exact BPF objects: **results/i-array-unified-20261005.tar.gz**. Actual native
L1 glue/config/compiler source supplement:
**results/i-array-unified-sources-20261005.tar.gz**.
[Full stage table and encoder handoff](STATUS.md#step-40--current-pin-unified-kvm-result).
Own obsolete native sources/intermediates and completed guest roots are
retired; completed results are compressed. Product-path Python/regex added
or restored: zero. End-of-round compiled/admitted/composed/clean-running
movement **+30/+1/+1/+0** overall, **+0/-1/-1/-2** on shared roots.
