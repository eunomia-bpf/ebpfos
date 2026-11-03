# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Rung 1 Native49/AOT51 retained matching cohort; C definitions in each configured ELF, excluding assembly and compiler aliases. Original source scratch is absent; the existing compile-source command reconstructs a census under the retained compiler profile using the shared cache. This is a new compilation census, not restored original per-function receipts or a clean original compiler snapshot. The completed v6 export and AOT51 images are reused; no compiler, verifier, exporter or image is rebuilt. Runtime inputs are reconstructed from the same Native49 modules and retained compiler profile with the final v6 backend; the original per-function BPF inputs were absent.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/repository/results/measure-nums-rung1-native49`.

Definition image: `/workspaces/VERIFIER-inputs/rung1-current/aot-inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 21236 |
| compiled | 21236 |
| running_ebpf_from_boot | 21236 |
| verified | 2042 |
| live_replaceable | unknown |
| native | 0 |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The paired AOT workloads match native Linux; this describes the supplied image only.

## Runtime and live-replacement follow-up

The standard `python3 -m tools.eval measure --rung 01-minimal --config experiments/measure/rungs/01-minimal/config.json --resume` invocation ended with exit 1 on 2026-11-02. The runtime subprocess returned 1 after 22111.115680801682 seconds; its linked guest did not emit `RT_COMPONENT_COMPLETE` within the retained 21600-second guest window. Receipts: `/workspaces/nums-inputs/runtime-measure.rc`, `results/measure-nums-rung1-native49/runtime-status.json`, `runtime.log`, `runtime/linked-serial.log.gz`, and `stages/runtime/result.json`. No complete linked output archive, transaction tiers or workload comparison was produced. Runtime running, verified, live-replaceable and native therefore remain unknown, not zero. The canonical Native49/AOT51 boot counts remain unchanged.

While the original linked guest was active, NUMS read-only QMP samples repeatedly located its active CPU at Native49 `bpf_get_kallsym+0x47`; other CPUs were idle. This matches the already documented repeated head traversal in [the cold symbol-reader report](../../../../aot/runtime-rungs/symbol-reader/analysis.md). That report qualifies a different native build and requires a matching kernel/compiled/prepared set. It is not a drop-in repair for this frozen Native49 attempt. The terminal receipt proves an incomplete guest; it does not isolate every contributor to its elapsed time.

The current matching AOT51 live-entry check also has no successful publication/restoration. The retained actual KVM transaction in `results/link-rung1-retained-components.tar.gz`, member `link-rung1-retained-components/kvm-matching-lifetime/aot-entry/run/transaction.json.gz`, returns -2 before publication (linked_entries 0, restored_entries 0). These diagnostic zeros are not a measured whole-image live-replaceable count. [LINK's weak-symbol report](../../../../aot/runtime-rungs/l1-weak-symbols/analysis.md) identifies lost weak-symbol relocation identity in the actual export; the handoff to COMPILER remains open. Earlier LIVEAOT images and separate Native9/reader-repair inputs do not replace the canonical cohort. The live-replaceable number remains unknown until matching publication, restoration and native-output receipts pass.

The earlier binding ENOSPC was repaired by retiring only superseded NUMS outputs, then retrying binding successfully; original failure and success receipts remain under `/workspaces/nums-inputs/receipts/runtime-inputs/`. Exactly one NUMS build remains at `/workspaces/nums-inputs/build`.

A long SSH call was unintentionally retried by the existing transport after a reset. NUMS stopped only that duplicate measurement and its guest, preserving the original invocation. Exact process evidence is `/workspaces/nums-inputs/receipts/duplicate-transport-retry.json`; recovery details are in `runtime-inputs/recovery.md`. Original open flat runtime logs were restored. Duplicate metadata and native outputs are preserved under `results/measure-nums-rung1-native49/runtime-transport-duplicate/`; original linked VM argv is recorded there. The current flat `runtime/native-command.json.gz` and `runtime/linked-command.json.gz` name the canceled duplicate `wk-workloads-9g_2tb7c` staging paths; `runtime-transport-duplicate/original-linked-process.json` identifies the original guest `wk-workloads-yedj9ztp` (PID 1282665). Both name the same Native49 image. The duplicate command records are not relabeled as original execution receipts. No runtime success is inferred from these mixed records. Previously pushed AOT CSV values and per-definition rows were unaffected.

Mechanism handoff: LINK owns complete runtime publication/restoration; COMPILER owns the optional-symbol export class. NUMS will resume the existing measurement after a qualified matching input set exists; it does not rebuild either mechanism or substitute cohorts. Rung 2 is not admitted yet: `/workspaces/.agent-state/full-test/functions.md` at 2026-11-02 19:05 UTC reports A passing and B failing, with the sole repaired IMAGE continuation still active.

Retention update,2026-11-03: after all NUMS jobs ended, operator-authorized cleanup retired the rebuildable compiled/prepared .bc/.o products. Small compiler census, logs, inventory, CSVs, receipts and current live controls remain. No canonical input was deleted. Full-runtime inputs must be regenerated before retry; see `/workspaces/nums-inputs/receipts/retention-cleanup-20261102T2358Z.json`. The12:06UTC runtime result preceded the19:17–23:57UTC maintenance pause. The later live follow-up is recorded in `../2026-11-02-02/analysis.md`.
