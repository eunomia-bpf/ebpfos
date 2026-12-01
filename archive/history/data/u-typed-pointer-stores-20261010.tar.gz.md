# u-typed-pointer-stores-20261010.tar.gz

Recorded 2026-10-10 from `results/u-typed-pointer-stores-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 2,158,592 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tests/typed-pointer-stores/README.md](../../../tests/typed-pointer-stores/README.md):

> ```sh
> python3 -P tests/typed-pointer-stores/run.py \
>   --canonical /workspaces/canonical/20261006-2d3e88d9f \
>   --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
>   --btf .build/u-endstate-kernel/vmlinux \
>   --types-plugin .build/u-typed-pointer-store-control/types.so \
>   --build .build/u-typed-pointer-store-control \
>   --out results/u-typed-pointer-stores-20261010
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-typed-pointer-stores-20261010/build.log.gz`: at  i641c |  D_E_FaIlNwEa_yLsO_CiKn_lGiUnAeR Dc_l1a(srse_a#d#__lnoacmke_#i#r_qt,  crlwalsosc_#k#)_,n        a\m
- `u-typed-pointer-stores-20261010/build.log.gz`: 585 | #define /workspaces/repository/kernel/kernel/bpf/verifier.c:6632:13: error: no member named 'off' in 'struct bpf_reg_state'
- `u-typed-pointer-stores-20261010/build-retry.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#33)
- `u-typed-pointer-stores-20261010/types.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `u-typed-pointer-stores-20261010.tar.gz:artifact-counts`: regular_files=89
- `u-typed-pointer-stores-20261010.tar.gz:artifact-counts`: member_bytes=2306391

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 89 regular files and read 83 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [u-typed-pointer-stores-20261010.tar.gz.001.csv](u-typed-pointer-stores-20261010.tar.gz.001.csv).
