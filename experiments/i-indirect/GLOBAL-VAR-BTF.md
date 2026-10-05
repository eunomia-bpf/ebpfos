# Global variable BTF image handoff

Completed lane evidence is now archived losslessly in
`results/i-global-var-btf-20261005.tar.gz` (69 files, about 11 MiB).
The `results/i-global-var-btf-20261005/...` paths below identify members of
that archive; extracted copies and obsolete owned builds have been removed.
R's stock and composed evidence is maintained separately by lane R.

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
sh experiments/i-indirect/run-global-var-btf-kvm.sh /path/to/bzImage checked.btf results/btf-check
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
`results/r-unified-a306-20261005/`; the compact lane summary, candidate and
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
