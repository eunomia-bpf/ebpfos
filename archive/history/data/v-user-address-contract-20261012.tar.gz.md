# v-user-address-contract-20261012.tar.gz

Recorded 2026-10-10 from `results/v-user-address-contract-20261012.tar.gz`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/USER-ADDRESS-CONTRACTS-20261012.md](../../../experiments/v-verifier/USER-ADDRESS-CONTRACTS-20261012.md):

> # User-address contracts
>
> Raw: `results/v-user-address-contract-20261012/`; key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Emit source user-address contracts independently of buffer/count inference | Original gains pending WK; generic `user_value` changes from unsized caller failure to independently admitted | 2,048 separate-native KVM observations, zero differences; 1,817 distinct observations |

Recorded command/input/tool observations:

- `v-user-address-contract-20261012/host-verified/legacy-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)
- `v-user-address-contract-20261012/host-verified/legacy-ir.log.gz`: !22 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-user-address-contract-20261012/host-verified/described-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-user-address-contract-20261012/negative-kernel/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-user-address-contract-20261012/negative-kernel/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-user-address-contract-20261012/host-verified/legacy-ir.log.gz`: source_filename = ".build/v-user-address-contract-20261012/host-verified/source.c"
- `v-user-address-contract-20261012/host-verified/legacy-ir.log.gz`: !1 = !DIFile(filename: ".build/v-user-address-contract-20261012/host-verified/source.c", directory: "/workspaces/repository", checksumkind: CSK_MD5, checksum: "0db938d8209a1fed737bec54a0dae6bb")
- `v-user-address-contract-20261012/host-verified/described-ir.log.gz`: source_filename = ".build/v-user-address-contract-20261012/host-verified/source.c"
- `v-user-address-contract-20261012/negative-read/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-user-address-contract-20261012/negative-read/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-user-address-contract-20261012/negative-read/bpf-kvm.log.gz`: libbpf: failed to load object '/program.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 191 regular files and read 137 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-user-address-contract-20261012/roles.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- v-user-address-contract-20261012/roles-final.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-user-address-contract-20261012.tar.gz.001.csv](v-user-address-contract-20261012.tar.gz.001.csv).
