# rt-native-direct-20261017-01

Recorded 2026-10-10 from `results/rt-native-direct-20261017-01`. Run date 2026-10-17 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt native direct 20261017 01. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-native-direct-20261017-01/objtool.log.gz`: /workspaces/repository/.build/rt-whole-scheduler-20261016-01/native-direct/native-vmlinux.o: warning: objtool: .eh_frame+0x4b44: data relocation to !ENDBR: bpf_selem_unlink_nofail+0x0
- `rt-native-direct-20261017-01/objtool.log.gz`: /workspaces/repository/.build/rt-whole-scheduler-20261016-01/native-direct/native-vmlinux.o: warning: objtool: .eh_frame+0xe1208: data relocation to !ENDBR: tty_ldisc_failto+0x0
- `rt-native-direct-20261017-01/objtool.log.gz`: /workspaces/repository/.build/rt-whole-scheduler-20261016-01/native-direct/native-vmlinux.o: warning: objtool: .eh_frame+0xde328: data relocation to !ENDBR: alps_passthrough_mode_v2+0x0
- `rt-native-direct-20261017-01/objtool.log.gz`: /workspaces/repository/.build/rt-whole-scheduler-20261016-01/native-direct/native-vmlinux.o: warning: objtool: .eh_frame+0xde49c: data relocation to !ENDBR: alps_passthrough_mode_v3+0x0
- `rt-native-direct-20261017-01/class.json.gz`: entries[247].status=already direct body
- `rt-native-direct-20261017-01/refresh-compiler-lookup.json.gz`: LLVM ERROR: invalid native set at byte 493795 in /workspaces/repository/.build/sc-l1-refresh-20261016/registration.def
- `rt-native-direct-20261017-01/image/linux-zoffset-symbols.log.gz`: 0000000000341b30 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 39 regular files and read 38 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-native-direct-20261017-01/controls.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-native-direct-20261017-01/refresh.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-native-direct-20261017-01/refresh-compiler-lookup.json.gz: JSON parsing failed; preserved diagnostic lines only

CSV extracts: [rt-native-direct-20261017-01.001.csv](rt-native-direct-20261017-01.001.csv).
