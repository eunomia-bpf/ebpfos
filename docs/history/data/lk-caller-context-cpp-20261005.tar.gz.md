# lk-caller-context-cpp-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-caller-context-cpp-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/V/U/I/S caller-context retry handoff (2026-10-05):** the remaining
> source-text/ELF-repair retry path is removed. `link --caller-context-retry
> MEMBER --input lowered.bc --out retry.bc` changes only one existing global
> member's LLVM/BTF linkage. Program roots, typed publication boundaries,
> imports and already-static functions refuse. `retry-policy.py` now only
> reads verifier logs/layout reports and launches C++ plus normal `llc`.
> Source/prototypes/executable sections stay unchanged; stale feedback clears
> old object/success artifacts. Real four-vCPU #108 stock feedback drives the
> adapter: global array-index member rejects unbounded access in 97 us;
> static retry admits **2 programs / 3 fixture functions / global 2, static 1 /
> 4 copies / duplication 1.33**, **48 CPU 0–3 comparisons**, verification
> **166 us**, scope joins **0**. Object exactly matches direct C++ output.
> **Costs unmeasured / linked composed 0 / gain 0**; no native publication or
> cohort improvement. R's separate c775 result stays **16 clean running /
> 19 bound of 1,009**. Raw `results/lk-caller-context-cpp-20261005.tar.gz`.
> General L1 import emission/full linked publication remain open; no removed
> producer restored/called. Own obsolete builds removed and results archived.

Recorded command/input/tool observations:

- `lk-caller-context-cpp-20261005/collection-controls/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-0tp3ov7x/image.c -o /tmp/lk-collection-0tp3ov7x/image.o
- `lk-caller-context-cpp-20261005/collection-controls/commands.log`: COMMAND pahole -J /tmp/lk-collection-0tp3ov7x/image.o
- `lk-caller-context-cpp-20261005/collection-controls/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-collection-0tp3ov7x/image.o --out /tmp/lk-collection-0tp3ov7x/types.json

Observed results (source statements, including failed attempts):

- `lk-caller-context-cpp-20261005/cohort-controls/controls.log`: subprocess.CalledProcessError: Command '['/workspaces/repository/.build/lk-component-linker/link', '--manifest', '/tmp/lk-cohort-adapter-ajop43gw/manifest.json.gz', '--plan-out', '/tmp/lk-cohort-adapter-ajop43gw/adapter/plan.json', '--coverage', '/tmp/lk-cohort-adapter-ajop43gw/coverage.tsv']' returned non-zero exit status 1.
- `lk-caller-context-cpp-20261005/collection-controls/commands.log`: actual linked import BTF function type mismatch: foo
- `lk-caller-context-cpp-20261005/collection-controls/actual-cycle-plan.json`: summary.per_function_admitted=0
- `lk-caller-context-cpp-20261005.tar.gz:artifact-counts`: member_bytes=189420
- `lk-caller-context-cpp-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=10
- `lk-caller-context-cpp-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 70 regular files and read 46 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-caller-context-cpp-20261005/host/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-caller-context-cpp-20261005/static-kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-caller-context-cpp-20261005.tar.gz.001.csv](lk-caller-context-cpp-20261005.tar.gz.001.csv).
