# sc-native-clock-20261012.tar.gz

Recorded 2026-10-10 from `results/sc-native-clock-20261012.tar.gz`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-CLOCK-20261012.md](../../archive/experiments/sc-static-calls/NATIVE-CLOCK-20261012.md):

> # Original regular clock boundary
>
> Raw: `results/sc-native-clock-20261012/` (compressed, retained).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Register declared `ktime_get_with_offset` with its actual BTF prototype and enum bound | `ktime_get_real`, `ktime_get_boottime`, `ktime_get_clocktai_ns`, scoped KVM | Same objects/loader: three reject on ten-entry image, three admit on eleven-entry image; original bodies and offsets 0/1/2 preserved |
> | Derive valid enum range from native BTF `TK_OFFS_MAX` | 0 credited separately | Eight KVM controls: four admit, four reject; negative/sentinel/unknown offsets and ordinary imports refuse |
> | Audit APIC authority coverage | 0 | Host readback only; `restore_override_callbacks` remains the indexed field writer, `__static_call_update` the key setter; map/raw/native effects and four update sites remain open |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-native-clock-20261012/contracts.serial.log.gz`: libbpf: prog 'native_control': BPF program load failed: -EACCES
- `sc-native-clock-20261012/contracts.serial.log.gz`: libbpf: prog 'native_control': failed to load: -EACCES
- `sc-native-clock-20261012/contracts.serial.log.gz`: /ktime_offset_real.o PASS rc=0 stage=load executed=false
- `sc-native-clock-20261012/contracts.serial.log.gz`: /ktime_offset_boot.o PASS rc=0 stage=load executed=false
- `sc-native-clock-20261012/contracts.serial.log.gz`: /ktime_offset_tai.o PASS rc=0 stage=load executed=false
- `sc-native-clock-20261012/ktime_get_real-pipeline-final.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/native-set-compiler/btf-types.so", "-passes=ebpfos-native-set,verify", "/workspaces/repository/.build/sc-native-clock/ktime_get_real-assembly-requirements.bc", "-o", "/workspaces/repository/.build/sc-native-clock/ktime_get_real-native.bc"], "rc": 0, "seconds": 0.05688772816210985, "stdout": "{\"native_entries\":1,\"native_bodies\":0,\"native_calls\":1,\"forwarded_user_addresses\":0}\n", "stderr": ""}
- `sc-native-clock-20261012/source-baseline.identity.json.gz`: elapsed_seconds=7.572651312686503
- `sc-native-clock-20261012/source-candidate.identity.json.gz`: elapsed_seconds=8.073987677693367

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 62 regular files and read 38 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-native-clock-20261012/ranking-authority-readback.json.gz: scalar [1].text too large for a key-data record

CSV extracts: [sc-native-clock-20261012.tar.gz.001.csv](sc-native-clock-20261012.tar.gz.001.csv).
