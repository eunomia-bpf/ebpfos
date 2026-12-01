# proto-percpu-zero-area-20261012-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-percpu-zero-area-20261012-preflight.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/percpu-zero-area-verified-steps/README.md](../../../experiments/proto/archive/loops/percpu-zero-area-verified-steps/README.md):

> analysis.md, measurements.csv,
> boundaries.csv, coverage.csv,
> native.csv, cases.csv and
> attempts.csv retain results and failed preparations. Raw
> compressed artifacts are in `results/proto-percpu-zero-area-20261012-preflight/`
> and `-01/` through `-05/`; execution is in `-04/`, complete named loads in `-05/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-percpu-zero-area-20261012-preflight/without-ms.log.gz`: kernel/include/linux/fs.h:2435:15: error: static assertion failed due to requirement 'sizeof(struct filename) % 64 == 0': sizeof(struct filename) % 64 == 0
- `proto-percpu-zero-area-20261012-preflight/without-ms.log.gz`: kernel/include/linux/ns_common.h:25:23: error: no member named 'ns_id' in 'struct ns_common'
- `proto-percpu-zero-area-20261012-preflight/without-ms.log.gz`: {"argv": ["clang-18", "-nostdinc", "-I", "kernel", "-I", "kernel/arch/x86/include", "-I", ".build/kvm-test-kernel-x86_64/arch/x86/include/generated", "-I", "kernel/include", "-I", ".build/kvm-test-kernel-x86_64/include", "-I", "kernel/arch/x86/include/uapi", "-I", ".build/kvm-test-kernel-x86_64/arch/x86/include/generated/uapi", "-I", "kernel/include/uapi", "-I", ".build/kvm-test-kernel-x86_64/include/generated/uapi", "-include", "kernel/include/linux/compiler-version.h", "-include", "kernel/include/linux/kconfig.h", "-include", "kernel/include/linux/compiler_types.h", "-D__KERNEL__", "-DKBUILD_MODNAME=\"percpu\"", "-DKBUILD_BASENAME
- `proto-percpu-zero-area-20261012-preflight/without-ms.log.gz`: In file included from experiments/proto/archive/loops/percpu-zero-area-verified-steps/source.c:3:
- `proto-percpu-zero-area-20261012-preflight/without-ms.log.gz`: kernel/arch/x86/include/asm/processor.h:541:17: warning: taking address of packed member 'sp0' of class or structure 'x86_hw_tss' may result in an unaligned pointer value [-Waddress-of-packed-member]
- `proto-percpu-zero-area-20261012-preflight/ms.log.gz`: {"argv": ["clang-18", "-fms-extensions", "-fcf-protection=branch", "-nostdinc", "-I", "kernel", "-I", "kernel/arch/x86/include", "-I", ".build/kvm-test-kernel-x86_64/arch/x86/include/generated", "-I", "kernel/include", "-I", ".build/kvm-test-kernel-x86_64/include", "-I", "kernel/arch/x86/include/uapi", "-I", ".build/kvm-test-kernel-x86_64/arch/x86/include/generated/uapi", "-I", "kernel/include/uapi", "-I", ".build/kvm-test-kernel-x86_64/include/generated/uapi", "-include", "kernel/include/linux/compiler-version.h", "-include", "kernel/include/linux/kconfig.h", "-include", "kernel/include/linux/compiler_types.h", "-D__KERNEL__", "-DK
- `proto-percpu-zero-area-20261012-preflight/ms.log.gz`: In file included from experiments/proto/archive/loops/percpu-zero-area-verified-steps/source.c:3:
- `proto-percpu-zero-area-20261012-preflight/ms.log.gz`: kernel/arch/x86/include/asm/processor.h:541:17: warning: taking address of packed member 'sp0' of class or structure 'x86_hw_tss' may result in an unaligned pointer value [-Waddress-of-packed-member]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-percpu-zero-area-20261012-preflight.tar.gz.001.csv](proto-percpu-zero-area-20261012-preflight.tar.gz.001.csv).
