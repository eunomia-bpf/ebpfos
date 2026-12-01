# rt-busybox-vm-20261012-01.tar.gz

Recorded 2026-10-10 from `results/rt-busybox-vm-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/vm-analysis.md](../../archive/experiments/rt-component-runtime/vm-analysis.md):

> Raw evidence is `results/rt-busybox-vm-20261012-01/` through `-06/`; the final
> run is `-06/`. Sources, preprocessed kernel declarations, compiler records,
> IR, objects, BTF contracts, disassembly, serial streams, guest output,
> verifier logs and work directories are retained compressed. Both guests use
> four vCPUs, 1 GiB, KVM and the in-place L1 image
> `.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
> `1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
> Linux is 7.1.8 and LLVM is 18.1.3. The captured compiler pipeline uses seven
> stages and 23 plugins. Version two additionally uses ordinary LLVM O3
> optimization; neither source body is edited. The objects stay resident.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-busybox-vm-20261012-01/probe.log.gz`: /workspaces/repository/.build/u-core-cpu/kernel-source/arch/x86/include/asm/processor.h:541:17: warning: taking address of packed member 'sp0' of class or structure 'x86_hw_tss' may result in an unaligned pointer value [-Waddress-of-packed-member]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-busybox-vm-20261012-01.tar.gz.001.csv](rt-busybox-vm-20261012-01.tar.gz.001.csv).
