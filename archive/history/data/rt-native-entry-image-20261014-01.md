# rt-native-entry-image-20261014-01

Recorded 2026-10-10 from `results/rt-native-entry-image-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt native entry image 20261014 01. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-native-entry-image-20261014-01/controller.log.gz`: RuntimeError: replacement must identify one retained archive object: /kernel/bpf/btf.o
- `rt-native-entry-image-20261014-01/controller.log.gz`: subprocess.CalledProcessError: Command '['python3', '/workspaces/repository/.build/rt-native-entry-20261014-01/native_set/relink_registered_image.py', '--base', '/var/tmp/sc-native-inline-cr4-20261012/image', '--source', '/workspaces/repository/.build/rt-native-entry-20261014-01/source', '--archive', '/workspaces/repository/.build/wk-typed-store-20261014T092314Z/image/vmlinux.a', '--native-set', '/workspaces/repository/.build/wk-typed-store-20261014T092314Z/image/native-list/linux/ebpfos_native_set.def', '--replacement', 'kernel/bpf/syscall.o=/workspaces/repository/.build/rt-native-entry-20261014-01/syscall.o', '--replacement', 'ker

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 24 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-native-entry-image-20261014-01.001.csv](rt-native-entry-image-20261014-01.001.csv).
