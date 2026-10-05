# Unified cohort orchestration

`unified_cohort.py` launches compiler tools and records their outcomes. The
product path contains no Python source/IR/ELF generator or post-codegen repair.
The kernel/compiler split is [design.md](../docs/design.md#kernel-versus-toolchain).

## Compiler interface

A JSON configuration supplies:

- `input`: pinned whole-kernel LLVM bitcode.
- `cohort`: TSV with a `function` column (the canonical 1,031 names).
- `btf`: the matching native ELF/BTF.
- `splitter`, `native_addresses`, `native_btf_functions`: U's C++ native cut
  executable and its matching-image inputs; optional `split_args` adds its
  documented flags. The driver joins the C++ inventory to cohort names and
  passes selected numeric IDs back to that executable.
- `entry_plugin`: I's C++ `ebpfos-route-entry` LLVM plugin. It receives
  `EBPFOS_ROUTE_BTF` and `EBPFOS_ROUTE_SYMBOL`; its JSON supplies the real entry
  name and concrete entry failures. It emits the intact source ABI, including
  pointers, integer widths and aggregate ABI attributes.
- `steps`: ordered LLVM invocations, each with `stage` (`lower` or `link`),
  `plugins`, `passes`, and optional `args`. Lane-owned C++ passes handle native
  imports, machine operations, types, authority and ABI lowering. `env` supplies
  their documented compiler inputs; Python does not analyze signatures.
- Optional `opt`, `llc`, `llc_args`, `jobs` (at most four), compiler/extraction
  timeouts. Empty `steps` is useful for host fixtures, not a complete kernel
  lowering recipe.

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
route object. Per-function temporary IR is removed after codegen. Results
include `build.tsv`, `outcomes.tsv`, compiler logs and entry metadata JSON.
`built` means BPF object emission only. Accepted, loaded, running, compiled-call
and fallback counts remain `null` until a real guest measures them.

`--phase inspect` is a host diagnostic: one invocation of the C++ entry pass
checks whole-source entry coverage without writing bitcode or generating BPF.
Its `entry_ready` count is never a compiled, admitted or execution count.

## Guest interface

`--phase round` sequences extract, build and run; it requires the guest
command before starting extraction. `--phase run` invokes the configured `guest_command` argument list, without a
shell. It receives `UNIFIED_OBJECTS`, `UNIFIED_BUILD_TABLE`, `UNIFIED_COHORT` and
`UNIFIED_OUT` and `UNIFIED_OUTCOMES`. S's runner must consume those exact objects, use the direct L1
entry, load every built candidate in the matching four-vCPU KVM guest and
compose all accepted candidates together. No guest command is configured for
the incomplete direct-entry integration; the driver reports execution as
unmeasured instead of reusing redirection counts.

An optional `report_command` receives the same environment after a successful
guest driver and writes the measured round report. M2's `record-unified-round.py --outcomes ... --guest-log ...` consumes the final
compiler outcomes plus the real guest log. S's runner must report stock load,
publication, installed entries, per-function compiled/fallback counters,
BusyBox output equality, and guest exit. Use its real console log as evidence;
the driver log is not a KVM execution result.

Host tests: `python3 runtime/test_unified.py`. They exercise the actual C++
entry pass and LLVM object emission, missing-source classification, absence of
admission/execution claims and temporary IR cleanup.

## 2026-10-05 integration step

Replaced the unfinished Python entry/helper/contract generators after
`bf36c005`/`c2f61029`; removed the unfinished type-sharing generator and native
relocation draft, and reverted R's unfinished legacy runner changes. Retained
M2's separate include-order fix. Deleted approximately 4 GiB of obsolete cut
and prepared IR from R's work directory.

On `/workspaces/canonical/20261004-f696333e3/`, LLVM 18.1.3 and I's current
C++ entry pass emitted **1,013 entries / 18 missing native BTF function
records** across the 1,031 names. This is LLVM entry emission only, not native
ABI compatibility, BPF object emission, verifier admission or execution.
Raw JSON, failure names and four passing host orchestration tests:
`results/r-unified-direct-20261005/`. The old preparation attempt is marked
incomplete in `results/r-unified-cohort-20261005/INCOMPLETE.md`.

S's new direct bound-slot entry and matching guest loader are still being
integrated. No complete direct-entry cohort KVM round has run. Built,
accepted, loaded, running, compiled-call and fallback counts for that pipeline
remain unmeasured. The last completed diagnostic redirection measurement is
unchanged: **31 composed / 29 exercised / 792 compiled calls / zero native
fallbacks**, identical BusyBox output;
`results/r-native-object-route-20261005/final/console.log`. The cited old
892-built / 222-admitted probe census is historical, not a unified acceptance
result. This orchestration step changes no measured execution count.
