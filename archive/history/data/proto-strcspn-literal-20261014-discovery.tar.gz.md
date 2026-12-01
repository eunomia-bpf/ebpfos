# proto-strcspn-literal-20261014-discovery.tar.gz

Recorded 2026-10-10 from `results/proto-strcspn-literal-20261014-discovery.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/strcspn-literal-inner-bound/analysis.md](../../../experiments/proto/archive/native-abi/strcspn-literal-inner-bound/analysis.md):

> - `results/proto-strcspn-literal-20261014-discovery/`: C++ scans only actual
>   calls to the selected function, records literal global/offset/caller data,
>   and extracts only that original body and the two global initializers.
>   Canonical IR is read in place; the selected compressed IR is 2,779 bytes.
>   No verifier or guest runs in this phase.
> - `results/proto-strcspn-literal-20261014-preflight/`: all four BPF forms and
>   original/observed native bodies emit successfully. Both constant inner
>   scans fold, leaving one loop and a 14-word record. No KVM requested.
> - `results/proto-strcspn-literal-20261014-01/`: the first full pair succeeds.
>   It preserves construction sources, IR, objects, kernel/compiler identity,
>   admission logs, native inputs/oracle, compiled events and pending records.
>   Large binaries are compressed inside each guest and compressed again by
>   the retained transport. The final independent report passes.

Recorded command/input/tool observations:

- `proto-strcspn-literal-20261014-discovery/source-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-strcspn-literal-20261014-discovery.tar.gz.001.csv](proto-strcspn-literal-20261014-discovery.tar.gz.001.csv).
