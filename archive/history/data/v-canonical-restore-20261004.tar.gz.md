# v-canonical-restore-20261004.tar.gz

Recorded 2026-10-10 from `results/v-canonical-restore-20261004.tar.gz`. Run date 2026-10-04 (name); workstream V; stored allocation 53,248 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> I rebuilt Linux at the original kernel commit `515e6c58c` with Clang/LLVM
> 18.1.3 and the recorded full-LTO config (SHA-256
> `b4443ef57542ef491f73e8f4f262887388f24f180977e8b07990074f6fb8c485`).
> The build used the original `7.1.8+` release, host, and timestamp. A second
> build also used the original `/tmp/p-atomicxor8-20261003/` source and output
> paths. Both produced the same-size 2,851,840-byte image, but neither matched
> the canonical image or IR hashes. The original-path build yielded image
> `0fe3e9d410e5000314bb7d1a3dba2ad89f979cbeeba85e1a8b689c4095574dc2`
> and IR `721a564306e6f6f1482da07f02a56aaf87605daab89b7f98ccd1e76213e9320e`;
> the alternate-path build yielded image
> `ae7ac1b1a60bce574dd61283c2f2d5197fac1528f54e2df822d9d42a91ddac13`
> and IR `aefcacfb7d421b5c767a4665e9d94a7e2afbbc5be114be0161b39c8388b2c36f`.
> Resolved configs match byte-for-byte. The original and original-path rebuild
> ELFs have equally sized `.text`, `.rodata`, and `.data` sections but differing
> contents, so the rebuilt IR is not a matching-image substitute. Raw build
> logs, config and hashes are in `results/v-canonical-restore-20261004/`.
> I restored the exact retained guest image (SHA-256
> `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`)
> at the canonical path. The required linked IR is still absent.

Recorded command/input/tool observations:

- `v-canonical-restore-20261004/lto-link-command.txt`: ld.lld --save-temps -m elf_x86_64 -mllvm -import-instr-limit=5 -z noexecstack -r -o /workspaces/repository/.build/v-canonical-restore/lto-vmlinux.o -T .tmp_initcalls.lds --whole-archive vmlinux.a --no-whole-archive --start-group --end-group
- `v-canonical-restore-20261004/inputs.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `v-canonical-restore-20261004/original-path/lto-link-command.txt`: ld.lld --save-temps -m elf_x86_64 -mllvm -import-instr-limit=5 -z noexecstack -r -o /tmp/p-atomicxor8-20261003/lto-vmlinux.o -T .tmp_initcalls.lds --whole-archive vmlinux.a --no-whole-archive --start-group --end-group

Observed results (source statements, including failed attempts):

- `v-canonical-restore-20261004/build.log`: CC      kernel/panic.o
- `v-canonical-restore-20261004/build.log`: CC      arch/x86/boot/compressed/error.o
- `v-canonical-restore-20261004/build.log`: Kernel: arch/x86/boot/bzImage is ready  (#1)
- `v-canonical-restore-20261004/original-path/build.log`: CC      kernel/panic.o
- `v-canonical-restore-20261004/original-path/build.log`: CC      arch/x86/boot/compressed/error.o
- `v-canonical-restore-20261004/original-path/build.log`: Kernel: arch/x86/boot/bzImage is ready  (#1)

The extract contains 12 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 13 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [v-canonical-restore-20261004.tar.gz.001.csv](v-canonical-restore-20261004.tar.gz.001.csv).
