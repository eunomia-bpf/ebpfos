# rt-busybox-pcpu-20261012-01.tar.gz

Recorded 2026-10-10 from `results/rt-busybox-pcpu-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/pcpu-analysis.md](../../archive/experiments/rt-component-runtime/pcpu-analysis.md):

> Selection run 01 reads canonical
> IR in place and extracts only this function. Its two machine-call entries in the
> selection graph are integer `tzcnt` instructions. Existing assembly/integer
> lowering converts both to ordinary eBPF arithmetic with zero KOperation bindings;
> no KOperation or native-set entry is added. LLVM has merged the eight-integer IR
> structure with another identical record. Source debug information and original
> BTF identify it as `pcpu_block_md`; the IR structure spelling is not its identity.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-busybox-pcpu-20261012-01.tar.gz.001.csv](rt-busybox-pcpu-20261012-01.tar.gz.001.csv).
