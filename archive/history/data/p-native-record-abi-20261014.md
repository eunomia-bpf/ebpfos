# p-native-record-abi-20261014

Recorded 2026-10-10 from `results/p-native-record-abi-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-record-abi-20261014.md](../../../experiments/p-asm-files/native-record-abi-20261014.md):

> WK image `.build/p-native-record-abi-20261014/image-machine`,
> SHA`039a293b1d2fd739f6b1ecc4ba127f88b5013dba9473fa5bac14c250e976c5fe`;
> compiler definition, capture separate.
> The retired pahole1.31 executable was rebuilt from its upstream release;
> 40 retired thin-archive members prevent ordinary replay. Existing complete
> native `vmlinux.o` is linked in place, adding the wrapper and one unchanged
> registration implementation under distinct local names. Linux performs final
> link/BTF/boot construction; canonical IR/BTF/images are never copied.

Recorded command/input/tool observations:

- `p-native-record-abi-20261014/scalar-record-family/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-record-abi-20261014/scalar-record-family-final/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-record-abi-20261014/lowered-before/11385/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/types.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/abi.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/subprograms.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so -load-pass-plugin=/work

Observed results (source statements, including failed attempts):

- `p-native-record-abi-20261014/relink.log.gz`: RuntimeError: Traceback (most recent call last):
- `p-native-record-abi-20261014/relink.log.gz`: FileNotFoundError: [Errno 2] No such file or directory: '/workspaces/repository/.build/v-native-register-packets-20261014/pahole-build/pahole'
- `p-native-record-abi-20261014/registry.guest.json.gz`: elapsed_seconds=8.035598455928266
- `p-native-record-abi-20261014/retained-results.json.gz`: [0].status=exported
- `p-native-record-abi-20261014/relink.log.gz`: raise RuntimeError(result.stderr.decode(errors="replace")[-2000:])
- `p-native-record-abi-20261014/image-resume/linux-final-link.log.gz`: removed VAR 26218 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549592 size=8 source_size=8 matches=0
- `p-native-record-abi-20261014/image-resume/linux-final-link.log.gz`: kept 66201 types; removed 583 invalid allocation descriptions
- `p-native-record-abi-20261014/image-resume/linux-zoffset-symbols.log.gz`: 00000000002eed10 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 254 regular files and read 165 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-record-abi-20261014.001.csv](p-native-record-abi-20261014.001.csv), [p-native-record-abi-20261014.002.csv](p-native-record-abi-20261014.002.csv), [p-native-record-abi-20261014.003.csv](p-native-record-abi-20261014.003.csv), [p-native-record-abi-20261014.004.csv](p-native-record-abi-20261014.004.csv).
