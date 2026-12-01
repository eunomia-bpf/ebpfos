# p-native-live-retain-20261014

Recorded 2026-10-10 from `results/p-native-live-retain-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-live-retain-20261014.md](../../../experiments/p-asm-files/native-live-retain-20261014.md):

> WK image `.build/p-native-live-retain-20261014/image`, SHA`0d117f37078a562f5fbd2a57c850c9c223fada9c0e9c4c6130a4daf8c9770781`;
> definition; capture list separate.
> SC keeps code values/indirect sets; V/P retain the eight ABI barriers.
> Compressed raw `results/p-native-live-retain-20261014/` retains export selection,
> source/native shapes, image/BTF/KVM, generic controls and four caller pairs.
> An initial live-pipeline import stops before any comparison and is corrected.
> Canonical IR/BTF/images are borrowed. Raw stays until this analysis/CSVs push.

Recorded command/input/tool observations:

- `p-native-live-retain-20261014/registry/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-live-retain-20261014/image/linux-final-link.log.gz`: removed VAR 25453 __TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT .init.data offset=344760 size=24 source_size=24 matches=0
- `p-native-live-retain-20261014/image/linux-final-link.log.gz`: removed VAR 25455 __TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=344784 size=24 source_size=24 matches=0
- `p-native-live-retain-20261014/export-0.json.gz`: entries[0].status=exported
- `p-native-live-retain-20261014/registry.guest.json.gz`: elapsed_seconds=8.035828471183777
- `p-native-live-retain-20261014/export-3.json.gz`: entries[0].reason=no unused formals or more than five live registers
- `p-native-live-retain-20261014/lowered-after/7086/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/sections.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-native-live-retain-20261014/lowered-after/7086/native.bc", "-o", "/tmp/p-native-live-reta
- `p-native-live-retain-20261014/registry/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-live-retain-20261014/registry/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 135 regular files and read 102 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-native-live-retain-20261014/physical-source-native-shapes.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-native-live-retain-20261014.001.csv](p-native-live-retain-20261014.001.csv).
