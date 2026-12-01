# sc-native-user-window-20261012.tar.gz

Recorded 2026-10-10 from `results/sc-native-user-window-20261012.tar.gz`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-USER-WINDOW-20261012.md](../../archive/experiments/sc-static-calls/NATIVE-USER-WINDOW-20261012.md):

> # Native hardware boundaries
>
> Raw: `results/sc-native-user-window-20261012/` (compressed, retained).
> Key CSV; 58 differential rows.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Register original calibrated `__const_udelay`; preserve caller arithmetic | `__udelay`, `__ndelay`, scoped KVM loads; both unadmitted in WK `115821` | Multipliers 4295/5 and native relocations retained; delay callers were not executed |
> | Register complete original `strncpy_from_user`, `strnlen_user`, `check_zeroed_user` windows after stock-interface audit | 0 original callers credited | Separate native/eBPF KVM: 58/58 returns, complete 64-byte destinations and guards match, including truncation and partial faults |
> | Share nonadjacent count descriptions with kfunc stack liveness; retain signed-count bounds | 0 original callers credited | Same eleven objects: final four admit/seven reject; bounded signed control recovers without bytecode changes |

Recorded command/input/tool observations:

- `sc-native-user-window-20261012/oracle/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `sc-native-user-window-20261012/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Mon Oct 12 19:46:29 UTC 2026

Observed results (source statements, including failed attempts):

- `sc-native-user-window-20261012/contracts.serial.log.gz`: libbpf: prog 'native_control': BPF program load failed: -EINVAL
- `sc-native-user-window-20261012/contracts.serial.log.gz`: libbpf: prog 'native_control': failed to load: -EINVAL
- `sc-native-user-window-20261012/comparison.json.gz`: diagnostic_admitted=true
- `sc-native-user-window-20261012/contracts.serial.log.gz`: /strncpy_exact.o PASS rc=0 stage=load executed=false
- `sc-native-user-window-20261012/copy_strings-pipeline-final.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/induction.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/scaled.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/rounded.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/identities.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/roundtrips.so", "-load-pass-plugin=/workspaces/reposito
- `sc-native-user-window-20261012/copy_strings-pipeline-final.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/native-set-compiler/btf-types.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/abi.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/fences.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261012T163930Z/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-integers,ebpfos-btf-object-types,ebpfo
- `sc-native-user-window-20261012/copy_strings-pipeline-final.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/native-set-compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/.build/sc-native-user-window/copy_strings-types.bc", "-o", "/workspaces/repository/.build/sc-native-user-window/copy_strings-assembly-requirements.bc"], "rc": 1, "seconds": 0.11975613702088594, "stdout": "", "stderr": "error: unlowered x86 assembly: opcode=CALL64pcrel32; C call requires side effects and a proved clear direction flag in copy_strings at line 2160167834\n"}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 97 regular files and read 61 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-user-window-20261012.tar.gz.001.csv](sc-native-user-window-20261012.tar.gz.001.csv).
