# e1-canonical-frame-20261001.tar.gz

Recorded 2026-10-10 from `results/e1-canonical-frame-20261001.tar.gz`. Run date 2026-10-01 (name); workstream E1; stored allocation 401,408 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md):

> The effects-mode read/write entries now use the canonical 304-byte
> `ebpfos_component_call_frame` layout: they validate the method and lengths,
> read the requested byte count from the eight-byte input, translate the route's
> nonblocking flag, and return the operation status plus an eight-byte moved
> count. Static size/offset assertions match the native ABI. These entries
> still construct fresh synthetic pipe state on every call, so the change is
> ABI wiring rather than a semantic pipe implementation. Both effects-mode
> objects compile (`results/e1-canonical-frame-20261001/`), and the four
> diagnostic baseline objects still load on stock 7.1.8 in KVM
> (`results/e1-canonical-frame-stock-20261001/guest.log`).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `e1-canonical-frame-20261001.tar.gz:artifact-counts`: regular_files=9
- `e1-canonical-frame-20261001.tar.gz:artifact-counts`: member_bytes=953928
- `e1-canonical-frame-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2

The extract contains 7 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 9 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [e1-canonical-frame-20261001.tar.gz.001.csv](e1-canonical-frame-20261001.tar.gz.001.csv).
