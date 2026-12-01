# u-sha-source-control-20261010.tar.gz

Recorded 2026-10-10 from `results/u-sha-source-control-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 8,810,496 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/sha-source-control-20261010.md](../../archive/experiments/u-imports/sha-source-control-20261010.md):

> Raw: `results/u-sha-source-control-20261010.tar.gz`, retained `summary.json`:
> all failed attempts, exact final C++ controls, small derived units/objects,
> command history, per-guest launch scripts, serial output and verifier logs.
> Canonical IR/BTF/images are referenced in place. C++ wrapper,
> control,
> guest orchestration.
> Build invocations are in raw `commands.json`; the final scope-fixed preparer
> uses `llvm-config-18 --cxxflags --ldflags --libs core irreader bitwriter transformutils`.
> The final control links canonical `libbpf-current-cc0b.a`, `-lelf -lz -lzstd`.
> After preparation, `opt-18 -passes=verify` and `llc-18 -march=bpf -mcpu=v3 -filetype=obj`
> produce the objects. Replay `sha_guests.py --work <built-controls> --out <new-run>`
> with `--canonical /workspaces/canonical/20261006-2d3e88d9f/image.bzImage`
> and `--l1 .build/u-endstate-kernel/arch/x86/boot/bzImage`.

Recorded command/input/tool observations:

- `u-sha-source-control-20261010/compiler-identity.log`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `u-sha-source-control-20261010/static-1-build-final.log`: !144 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `u-sha-source-control-20261010/static-2-build-final.log`: !144 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `u-sha-source-control-20261010/control-build.log`: tests/scalar-switches/sha_control.cpp:21:54: error: non-constant-expression cannot be narrowed from type 'int' to '__u32' (aka 'unsigned int') in initializer list [-Wc++11-narrowing]
- `u-sha-source-control-20261010/guest-followup-btf-name.log`: "stock_global": "libbpf: elf: skipping unrecognized data section(25) .eh_frame\nlibbpf: elf: skipping relo section(26) .rel.eh_frame for section(25) .eh_frame\nlibbpf: prog 'sha_control': BPF program load failed: -E2BIG\nlibbpf: prog 'sha_control': failed to load: -E2BIG\nlibbpf: failed to load object '/global-1.o'\nSHA_BTF root_linkage=1\nSHA_LOAD rc=-7 errno=7\nEXIT=4\n",
- `u-sha-source-control-20261010/bpf-execution/linux-summary.txt`: PX3_EXIT=0
- `u-sha-source-control-20261010/btf-name-failure/linux-summary.txt`: PX3_EXIT=0
- `u-sha-source-control-20261010/canonical/linux-summary.txt`: PX3_EXIT=0
- `u-sha-source-control-20261010.tar.gz:artifact-counts`: regular_files=152
- `u-sha-source-control-20261010.tar.gz:artifact-counts`: member_bytes=14929576
- `u-sha-source-control-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=12

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 152 regular files and read 87 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [u-sha-source-control-20261010.tar.gz.001.csv](u-sha-source-control-20261010.tar.gz.001.csv).
