# Weak symbols disappeared before AOT entry discovery

## Question

Why does L1 preparation return ENOENT on the matching AOT51 image when the target is resident and its AOT entry record exists?

## Setup

The primary `test_source_live_replace[aot-entry]` retry remains failed before publication under `results/link-rung1-retained-components/kvm-matching-lifetime/`, retained centrally as `20261101T061648Z`. It consumes the retained component control inputs with the passing Native49/AOT51 image pair. There is no earlier passing matched AOT51 baseline and no attributed breaking commit. The older init-lifetime hypothesis was false.

A focused real KVM reproduction reuses that image, loader, prepared objects and complete supplied control plan. It invokes the same L1 preparation with a trivial workload, which is never reached. The guest has 2048 MiB and hardware breakpoints at the original call/return addresses in `entry_prepare`; no kernel instruction or entry padding is added. `results/link-l1-current51-debug/guest.py`, `guest-input-command.json` and `lookup.gdb` retain the actual recipe. The final image and its ELF are the retained `TEST-inputs/rung1-native49-aot-pass/aot.{bzImage,vmlinux}` products.

The existing ELF reader compares the original packaged BPF object with its actual exported x86 object. No Source compilation, re-export, AOT relink, measurement command or complete-rung runtime retry is run.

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

## Limits and conclusion

The hardware observation isolates the cold entry-location failure; native target lookup succeeds. Together with the source/export comparison and final instructions, it identifies lost weak-symbol relocation identity as the generic export class behind this reproducer. It establishes no full runtime publication, workload equality or restoration. The full Native9 cohort remains independently failed on the private target `entry_prepare`; the focused retained-component intake proof does not replace either failed function check.

COMPILER is handed the shared optional-symbol export repair in `experiments/p-compiler/measure-handoff.md`: preserve absent weak-symbol identity through the existing load/JIT-export path and normal ELF weak binding. Controls must exercise the same exported object both with the symbol absent and with a definition supplied at final link. Existing strong imports, ordinary weak-zero runtime behavior, typed interfaces and verifier permissions must remain intact. This is a class repair, not a special case for the table names above. There is no per-function patch or new Native exception here.

The unrelated LINK component catalog was stopped with SIGTERM at TEST's request before IMAGE's priority Source recovery. Its real interrupted status and memory snapshot remain in `results/link-rung1-retained-components/`; it is not a compiler failure or a completed catalog. No further catalog, guest or Source job is scheduled by this handoff.
