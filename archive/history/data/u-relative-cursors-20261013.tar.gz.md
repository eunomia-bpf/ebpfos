# u-relative-cursors-20261013.tar.gz

Recorded 2026-10-10 from `results/u-relative-cursors-20261013.tar.gz`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/relative-cursors-20261013.md](../../archive/experiments/u-imports/relative-cursors-20261013.md):

> 85-row CSV,
> orchestration,
> extractor.
> Compressed raw: `results/u-relative-cursors-20261013/`, including actual
> objects, selected source, native/BPF outputs, verifier/serial logs and small
> compiler inputs. No canonical IR, BTF or image is copied; only two selected
> Linux units are extracted from WK's prepared module. No whole-image batch ran.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-relative-cursors-20261013/final-controls.log.gz`: AssertionError: pcpu_chunk_refresh_hint.step
- `u-relative-cursors-20261013/final-controls-pass.log.gz`: cursor-controls passed
- `u-relative-cursors-20261013/final-controls-pass.log.gz`: loop-controls passed
- `u-relative-cursors-20261013/final-controls-pass.log.gz`: call-controls passed
- `u-relative-cursors-20261013/loop-controls.log.gz`: escaping-local refusal and typed pointer storage: passed
- `u-relative-cursors-20261013/resume-core-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3662106 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 170 regular files and read 132 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-relative-cursors-20261013.tar.gz.001.csv](u-relative-cursors-20261013.tar.gz.001.csv).
