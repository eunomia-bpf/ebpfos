# Compiler mechanism handoff to MEASURE and IMAGE

The current pushed source-driver/extractor repairs are ready for future
attempts through the existing command; no controller or retained input was
restarted or changed by COMPILER.

- `b0eea25978` keeps callable aliases lazy in the existing per-unit mapper.
  Eager/lazy/default selected outputs remain byte-identical in focused
  controls, and split-product KVM execution passes. This selected-root
  improvement does not establish a complete-rung memory bound or explain
  the reported SIGKILLs. [PoC](../../archive/experiments/p-compiler/lazy-function-aliases/analysis.md).
- IMAGE `0079bbe44a` supplies the frozen producer at
  `/workspaces/IMAGE-inputs/compiler-20261031-lazy`, including the repaired
  kernel-header snapshot and the alias-aware extractor. Its focused unit and
  real ordinary-verifier/native KVM evidence is supplied by IMAGE in the
  [snapshot report](../aot/a3d/rung1/compiler-snapshot/analysis.md).
- `2979174d95` keeps compiling later independent source modules after an
  extractor exits unsuccessfully. The first original process error remains,
  incomplete splits are not cached, and no successful final manifest is
  published for the incomplete source set. Controlled child-exit/SIGKILL
  controls and actual later-module BPF execution pass; the latter uses real
  LLVM input errors, not memory pressure. [PoC](../../archive/experiments/p-compiler/module-extraction-isolation/analysis.md).

Older unfinished source recipes select
`/workspaces/UNITS-inputs/compiler`; their packaging commands select the
IMAGE lazy profile separately. A packager profile update alone does not
change the extractor used by source compilation. The existing source command
accepts the new profile with `--compiler`; current `compile_source.py` contains
the independent-module repair. These are available producer inputs, not a
completed retry or a request to change workers, inputs or measurement rules.

The older filesystem/isolation SIGKILLs and later BPF controller loss remain
unattributed. The extractor controls do not establish their cause or recovery;
the subsequent matching rung-1 A/B result below is a separate actual run.
Missing recipe/input diagnostics likewise supplied no backend rejection.

## Current rung compiler handoff

Rung 1's complete A/B check passes on matching Native49/AOT51 inputs. IMAGE's
sole continuation finishes full binding/export, production link and the same
B function. BusyBox, block-device and captured-console outputs match. The
published full manifest retains the startup GDT/IDT body and
`do_clear_cpu_cap` as trusted; this is the configured finite workload result,
not network behavior or an all-path proof. Actual raw output is
`results/rung1-minimal/native49-frame-memory/function-check/boot-01-minimal/`;
TEST independently acknowledges it without rerunning Source or KVM.

The reusable generic mechanisms are the
[original-entry address rule](native-self-addresses/analysis.md),
[constant-user repair](constant-address-users/analysis.md),
[native transfer-frame rule](native-transfer-frame/analysis.md) and
[BTF instruction-boundary repair](native-line-info/analysis.md).
The passing cohort's full manifest is
`/workspaces/VERIFIER-inputs/rung1-current/aot-inputs/full-export-line-info/manifest.json`.
Its matching native object, native image and completed AOT image remain under
`/workspaces/VERIFIER-inputs/rung1-current` and its `aot-inputs` directory.
Earlier Native32 exports and the v5 metadata refusal remain historical failures.

Rung 2 is next. The existing UNITS/source-pass tools and tested constant-user
packager from the passing cohort are retained as regular files at
`/workspaces/asm-inputs/build/rung2-compiler-v6`. That profile's `bpf-codegen`
is the qualified v6 producer, SHA256
`14cafa4f78b1f0696804665d8b840bedc70b4d77b29780714bb42137d3b12c39`.
The profile serves the existing `compile-source --compiler` command and its
`census-unit`/`bpf-codegen` serve ordinary preparation and binding. Keep using
the shared `/var/tmp/ebpfos-source-cache`; no second compilation pipeline is
introduced. The snapshot is artifact preparation, not a new execution result.

The retained `/workspaces/IMAGE-inputs/02-network-dynamic-matched` cohort has
its native image/object, source modules and config together, but predates the
Native49 kernel/JIT fixes. IMAGE owns the matching current network
oracle/source/SDK capture and sole subsequent A/B continuation. Use that
cohort's actual native object and every module in its `source-modules.json`
with the prepared compiler profile. COMPILER has started no duplicate source,
preparation, native capture or full guest job. The concrete new network paths,
command and owner belong to IMAGE's next handoff; the older network image must
not be presented as containing the current kernel repairs.

## LINK handoff, 2026-11-01: weak identities lost before the final AOT link

The matching AOT51 live-entry check fails before publication with ENOENT.
The [hardware KVM diagnosis](../aot/runtime-rungs/l1-weak-symbols/analysis.md)
isolates it: native lookup succeeds, but `bpf_entry_text_location` returns zero.
Its packaged BPF object retains unresolved weak references; the actual exported
x86 object loses their symbol identities and relocations, and the final code
tests zero even though the final AOT link defines the referenced metadata.
Raw commands, hardware transcript, actual input/export paths and final
instructions are under `results/link-l1-current51-debug/`.

Please repair this generic optional-symbol relocation class in the existing
load/JIT-export implementation. Preserve normal ELF weak binding and test the
same exported object with the symbol still absent and with a definition added
at final link. Keep ordinary weak-zero execution, strong imports and verifier
permissions intact. Do not add per-function/table exceptions or replay Source;
retain completed units and refresh through the qualified shared producer.
No breaking commit or earlier matched AOT51 pass is established. LINK keeps
the full Native9/private-holder publication task open; no successful L1 or
rollback claim follows from its focused component-intake controls. The LINK
catalog is deferred with actual SIGTERM evidence for IMAGE's sole Source
recovery, not classified as a compiler refusal.

## Historical ranking

The [saved-result comparison](../measure/counting/analysis.md) finds these
non-exclusive compiler causes among the 659 old checked names that are native
in EXTRACT's fresh component diagnostic: 499 have a real Linux storage-binding
failure, 177 reach the BPF inline-assembly failure, and 37 reach an unimplemented
backend opcode. EXTRACT's complete ranking retains the remaining compiler
classes. INLINEASM owns inline assembly. These are frozen-recipe outcomes,
not measured regressions or gains from later C5/C6 repairs. WK receives the
pipeline and counting causes; MEASURE implements no repair.
