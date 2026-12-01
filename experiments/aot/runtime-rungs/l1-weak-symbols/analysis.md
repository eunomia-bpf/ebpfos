# Weak symbols disappeared before AOT entry discovery

## Question

Why does L1 preparation return ENOENT on the matching AOT51 image when the target is resident and its AOT entry record exists?

## Setup

The primary `test_source_live_replace[aot-entry]` retry remains failed before publication under `results/link-rung1-retained-components/kvm-matching-lifetime/`, retained centrally as `20261101T061648Z`. It consumes the retained component control inputs with the passing Native49/AOT51 image pair. There is no earlier passing matched AOT51 baseline and no attributed breaking commit. The older init-lifetime hypothesis was false.

A focused real KVM reproduction reuses that image, loader, prepared objects and complete supplied control plan. It invokes the same L1 preparation with a trivial workload, which is never reached. The guest has 2048 MiB and hardware breakpoints at the original call/return addresses in `entry_prepare`; no kernel instruction or entry padding is added. `results/link-l1-current51-debug/guest.py`, `guest-input-command.json` and `lookup.gdb` retain the actual recipe. The final image and its ELF are the retained `TEST-inputs/rung1-native49-aot-pass/aot.{bzImage,vmlinux}` products.

The existing ELF reader compares the original packaged BPF object with its actual exported x86 object. That hardware reproduction does not replay Source, re-export, relink AOT or retry the complete runtime cohort. A subsequent controlled weak-import execution below uses small synthetic source inputs through the existing production compiler and exporter, without replaying rung Source.

## Results

| Observation | Result | Evidence |
|---|---|---|
| Native lookup for BTF target 25098 | Returns the real resident address `0xffffffff812053e0` | `results/link-l1-current51-debug/gdb.log` |
| Existing AOT record | Present for that same address; offset zero, body size 172 | `results/link-rung1-retained-components/startup-target-diagnostic.json` |
| `bpf_entry_text_location` | Returns zero | `results/link-l1-current51-debug/gdb.log` |
| `entry_prepare` / actual owner | Returns -2 / owner exit 1, before publication | `gdb.log`, `guest/run/owner.rc.gz`, `guest/run/transaction.json.gz` in the same raw directory |
| Packaged BPF input | Retains undefined weak references to the AOT entry table and its count | `results/link-l1-current51-debug/weak-symbol-relocations.json` |
| Exported x86 object | Contains neither those symbol identities nor their relocations | Same artifact comparison |
| Final AOT instructions | Core entry-table guards test zero values instead of final symbol addresses | `results/link-l1-current51-debug/text-location.asm`, core branch at `0xffffffff814d0179` |

The BPF input is `/var/tmp/VERIFIER-rung1-current/prepared/0_10056/program.o`. The actual export is `VERIFIER-inputs/rung1-current/aot-inputs/full-export-line-info/batch-000/objects/entry-66-0.o`, selected by the complete manifest. Its weak symbols are unresolved while loading in the original native build. The existing libbpf extern relocation path substitutes zero for unresolved weak symbols; that path supplies no symbolic source identity to JIT export. The final AOT link later defines the entry tables, but these exported zero guards no longer have relocations to bind to them.

## Same-object final-link execution

The existing `test_optional_native_import_keeps_null_guard` now has an uncommitted extension that exports each control once while its weak import is absent. It executes that object first without a definition, then links that same object with a strong definition. The global definition holds 99; the function-address guard selects 23 when a definition exists. Native execution uses the same final-link definition. No re-export against the definition is allowed to hide the first export's lost relocation.

The real Native49 guest uses the existing qualified GCC exporter and production v6 backend from the regular-file global-types compiler profile. Exact environment, serialized command and pending test patch are retained in `results/link-weak-final-definition/`. Every guest has 2048 MiB; the full component catalog remains stopped. The test changes no production compiler, kernel or runtime code, and adds no collected test item.

| Control | Native result | Exported-body result |
|---|---|---|
| Absent weak global | Pass: returns 17 | Pass: returns 17 |
| Same global export, definition supplied at final link | Pass: returns 99 | Fail: exit 1 |
| Absent weak function address | Pass: returns 17 | Pass: returns 17 |
| Same function-address export, definition supplied at final link | Pass: selects 23 | Fail: exit 1 |

The complete focused command exits 1 in 40.1095 seconds. `execution-results.json`, `check.log`, `check.rc`, `check-status.json` and the individual compressed guest outputs retain the actual failures. This is a generic executable reproduction of the weak-import export class, not a repaired function check. The pending test extension stays uncommitted for COMPILER to qualify with the shared repair; the old absent-only behavior still passes.

## Limits and conclusion

The hardware observation isolates the cold entry-location failure; native target lookup succeeds. Together with the source/export comparison and final instructions, it identifies lost weak-symbol relocation identity as the generic export class behind this reproducer. It establishes no full runtime publication, workload equality or restoration. The full Native9 cohort remains independently failed on the private target `entry_prepare`; the focused retained-component intake proof does not replace either failed function check.

COMPILER is handed the shared optional-symbol export repair in `experiments/p-compiler/measure-handoff.md`: preserve absent weak-symbol identity through the existing load/JIT-export path and normal ELF weak binding. Controls must exercise the same exported object both with the symbol absent and with a definition supplied at final link. Existing strong imports, ordinary weak-zero runtime behavior, typed interfaces and verifier permissions must remain intact. This is a class repair, not a special case for the table names above. There is no per-function patch or new Native exception here.

The unrelated LINK component catalog was stopped with SIGTERM at TEST's request before IMAGE's priority Source recovery. Its real interrupted status and memory snapshot remain in `results/link-rung1-retained-components/`; it is not a compiler failure or a completed catalog. No further catalog, guest or Source job is scheduled by this handoff.

## Generic repair qualification, 2026-11-03

The operator assigned the NUMS agent temporary LINK ownership because the cluster LINK/COMPILER agents are unavailable until their quota reset. Kernel commit e2fae03aae401c1c2b7c2e9270c352c6748f1afc repairs the existing path without an AOT table/function exception. libbpf retains ELF weakness alongside its existing address-only source-BTF role. Unresolved weak imports use that symbolic role only when a native kernel capability probe succeeds; older kernels retain their previous weak-zero path, and resolved imports retain their existing scalar-symbol discovery.

The verifier permits an absent address only for a weak scalar declaration and retains its symbolic identity. Weak addresses remain unknown scalars so both guarded branches are checked, without granting pointer extent or call authority. Execution still receives the resolved address or zero. JIT export preserves the name and ELF weak binding. Weak PIC references use standard GOT-relative MOV rather than LEA, retaining zero under relocation. Strong/typed paths and caller-supplied operand validation are unchanged.

All four existing global/function-address and absolute/PIC KVM cases pass (100.64885716512799 seconds). Each object is exported once while the symbol is absent, then that identical export is executed with a definition supplied only at final link; native/exported-body outputs match in both cases. PIC controls are static PIE ET_DYN binaries with checked nonzero runtime load bias. Their user-mode fixture makes only allocated non-executable data with absolute-address relocations writable for startup relocation of kernel address tables. Instructions and production metadata permissions are unchanged. Earlier fixture-link failures and terminal receipts remain in raw previous-attempt folders.

Three existing host metadata items pass (2.893859401345253 seconds); no host test function was added. The six-file production kernel diff is 78 inserted/25 removed lines. Independent review found no blocking scope/correctness issue. Exact commands, patches, kernel outputs and terminal receipts: results/link-nums-runtime-repair/weak/.

The tested native capture is repaired build2 from the Native49 configuration, distinct from canonical Native49/AOT51. Its snapshot records the existing shared linker-header draft. Another workstream changed kernel/bpf/btf.c after that object was compiled; that draft is not in this captured native product or this repair commit. Retained native object/optimized IR own the cohort, not later shared-file contents. Full matched-source export/AOT, runtime publication and live restoration are next. The same agent repaired these mechanisms and will measure them; no independent builder-versus-measurer claim is made.

The direct compatibility capability control also passes on both actual kernels: Native49 reports scalar-symbol support 1 and weak-symbol support 0 (13.594106871634722 seconds); repaired Native2 reports both 1 (8.756234687753022 seconds). Receipts and compressed guest output are under results/link-nums-runtime-repair/weak/capability-{old,new}/. This tests the older-kernel fallback without changing the older image.

The full repaired cohort Source replay hit shared-volume ENOSPC before export. The zero-length status and terminal log were retained under results/link-nums-runtime-repair/full/compile-01-minimal/enospc-20261103/. Only unused NUMS Kbuild intermediate objects were deleted after native capture (499726375 bytes); native inputs and Source/cache products remain. The ordinary recipe resumed warm. This is a storage interruption, not a verifier, compiler or guest verdict. Other workstreams also freed volume space; their cleanup is not attributed to this agent.

Runtime reporting now consumes the full transaction restoration evidence already emitted by the existing loader, using the same required-copy, nonzero program/target identity and entry-link/kernel-rule predicate as the existing live-control join. Every configured cycle must confirm restoration. Missing evidence remains unknown; running tiers, init handling, the denominator and aggregation rules are unchanged. The focused measurement suite passes 44 tests and 4 negative subtests (1.04 seconds); raw command/status: results/link-nums-runtime-repair/measurement/. This is a reporting repair, not a new runtime acceptance claim.

The first warm Source producer terminated with exit0, but census preparation exited1 because four per-definition rows restored actual disk-full failures (three lowering passes and one backend command). Every affected terminal log explicitly records No space left on device. These are retained under full/compile-01-minimal/enospc-20261103/cached-failures-compilation.json and per-unit log folders; they are not compiler rejections or Native exceptions. The shared cache now treats that explicit diagnostic as transient when saving and restoring command and terminal compilation outcomes. Deterministic nonzero compiler results remain cached. Focused cache tests pass 41 items and18 subtests (1.77 seconds), including old cached disk-full failures and repeated retries. Raw command/status: results/link-nums-runtime-repair/measurement/storage-cache-focused-*.json. The ordinary Source recipe retries using the now complete extraction cache; full export/AOT/runtime acceptance is still pending.
