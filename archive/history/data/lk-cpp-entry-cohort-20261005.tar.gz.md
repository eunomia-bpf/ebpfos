# lk-cpp-entry-cohort-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-entry-cohort-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 987,136 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Exact capability ELF, four-vCPU canonical image `77679238...`, Linux 7.1.8 #1,
> libbpf 1.8: **0 programs loaded / 0 functions admitted**, resolving
> `bpf_ebpfos_component_fault` fails before verification (load wall 7.999 ms).
> This matches M2's current 546-root leading hub; R/S/I need one matching fault
> interface. The ten sample sources are also 0 admitted in M2's current
> per-function census; plugin snapshots differ, so no paired delta is claimed.
> Raw `results/lk-cpp-entry-cohort-20261005/`. Per-call costs unmeasured, linked
> BusyBox composed 0, full linked cohort unmeasured. No deleted producer used.

Recorded command/input/tool observations:

- `lk-cpp-entry-cohort-20261005/admission-controls/commands.log`: COMMAND clang -O1 -g -emit-llvm -c /tmp/lk-admission-units-c2odig8g/source.c -o /tmp/lk-admission-units-c2odig8g/source.bc
- `lk-cpp-entry-cohort-20261005/admission-controls/commands.log`: COMMAND clang -O1 -g -c /tmp/lk-admission-units-c2odig8g/source.c -o /tmp/lk-admission-units-c2odig8g/image.o
- `lk-cpp-entry-cohort-20261005/admission-controls/commands.log`: COMMAND pahole -J /tmp/lk-admission-units-c2odig8g/image.o

Observed results (source statements, including failed attempts):

- `lk-cpp-entry-cohort-20261005/admission-controls/commands.log`: compiled admission/export mismatch: ebpfos_program_a7937b64b8ca
- `lk-cpp-entry-cohort-20261005/admission-controls/stale-refusal.log`: compiled admission/export mismatch: ebpfos_program_a7937b64b8ca
- `lk-cpp-entry-cohort-20261005/admission-controls/layout.tsv`: rows=7
- `lk-cpp-entry-cohort-20261005/admission-controls/static-entries.tsv`: rows=2
- `lk-cpp-entry-cohort-20261005/admission-controls/commands.log`: COMMAND opt -load-pass-plugin=/workspaces/repository/.build/lk-component-linker/plugins/route_entry.so -passes=ebpfos-route-entry,verify /tmp/lk-admission-units-c2odig8g/cut/units/0.bc -o /tmp/lk-admission-units-c2odig8g/first.bc
- `lk-cpp-entry-cohort-20261005/caps-final.log`: {"component": "struct:cpu_vfs_cap_data", "stage": "opened", "reason": "", "members": 2, "programs": 2, "admitted": null, "running": null, "per_call_cost": null, "composed_count": null}
- `lk-cpp-entry-cohort-20261005/ptdesc-fixed-final.log`: libbpf: failed to find BTF for extern '__alloc_frozen_pages_noprof' [250] section: -2
- `lk-cpp-entry-cohort-20261005/ptdesc-fixed-final.log`: {"component": "struct:ptdesc", "stage": "open", "reason": "libbpf open -2", "members": 2, "programs": null, "admitted": null, "running": null, "per_call_cost": null, "composed_count": null}

The extract contains 5,885 observation/field/table rows from 195 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 792 regular files and read 501 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-entry-cohort-20261005.tar.gz.001.csv](lk-cpp-entry-cohort-20261005.tar.gz.001.csv).
