# sc-global-scalar-20261013.tar.gz

Recorded 2026-10-10 from `results/sc-global-scalar-20261013.tar.gz`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-native-global-scalar-20261013.md](../../../docs/history/wk-runs/wk-native-global-scalar-20261013.md):

> Readback of SC's complete `contracts-final`, `exception-final`, `originals-final`
> and `sibling-final` KVM records reproduces 16 final scalar controls (four accept,
> twelve reject). The original `apic_send_IPI_allbutself` has named global-body
> success on the annotated form; its baseline rejects, and the sibling retains
> its CPU-derived negative-offset refusal. These are SC's scoped load observations,
> not new WK loads or full-run gains. Hardware execution, full closure and BusyBox
> replacement remain unmeasured here. Initial SC diagnostics stay in
> `results/sc-global-scalar-20261013/`; the later exception/sibling records supply
> the final controls, preserving those earlier failures.

Recorded command/input/tool observations:

- `sc-global-scalar-20261013/clang-18-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-global-scalar-20261013/contracts.serial.log.gz`: libbpf: prog 'native_control': BPF program load failed: -EACCES
- `sc-global-scalar-20261013/contracts.serial.log.gz`: libbpf: prog 'native_control': failed to load: -EACCES
- `sc-global-scalar-20261013/contracts.serial.log.gz`: /global_scalar_zero.o PASS rc=0 stage=load executed=false
- `sc-global-scalar-20261013/contracts.serial.log.gz`: /global_scalar_last.o PASS rc=0 stage=load executed=false
- `sc-global-scalar-20261013/callers.json.gz`: [2].status=compiled
- `sc-global-scalar-20261013/callers.json.gz`: [3].status=compiled
- `sc-global-scalar-20261013/originals-new.identity.json.gz`: elapsed_seconds=8.54074792843312

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 151 regular files and read 107 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-global-scalar-20261013.tar.gz.001.csv](sc-global-scalar-20261013.tar.gz.001.csv).
