# px3-private-stack-nmi-20261010-02.tar.gz

Recorded 2026-10-10 from `results/px3-private-stack-nmi-20261010-02.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/private-stack-nmi/README.md](../../../experiments/proto/archive/native-abi/private-stack-nmi/README.md):

> Earlier runs remain part of this analysis. `results/px3-private-stack-nmi-20261010-01/`
> runs only the native control: x2APIC `send_IPI_self(NMI_VECTOR)` produces zero
> observed NMIs, 256 timeouts, guest failures=2 and exit=1. Its selected driver
> writes SELF_IPI; no BPF execution is claimed. The supplied `nmi_watchdog=0`
> option is unrecognized and removed on retry; this image has no hard-lockup
> detector. `results/px3-private-stack-nmi-20261010-02/` fails module modpost
> before any guest because the CPU-addressed static-call wrapper's two symbols
> are not exported. The final fixture uses the exported APIC driver interface.
> See the APIC setup lesson.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px3-private-stack-nmi-20261010-02/build.log.gz`: ERROR: modpost: "__SCT__apic_call_send_IPI" [probe.ko] undefined!
- `px3-private-stack-nmi-20261010-02/build.log.gz`: ERROR: modpost: "__SCK__apic_call_send_IPI" [probe.ko] undefined!
- `px3-private-stack-nmi-20261010-02/build.log.gz`: make[3]: *** [/workspaces/repository/kernel/scripts/Makefile.modpost:147: Module.symvers] Error 1
- `px3-private-stack-nmi-20261010-02/build.log.gz`: make[2]: *** [/workspaces/repository/kernel/Makefile:2115: modpost] Error 2
- `px3-private-stack-nmi-20261010-02/build.log.gz`: make[1]: *** [/workspaces/repository/kernel/Makefile:248: __sub-make] Error 2
- `px3-private-stack-nmi-20261010-02/build.log.gz`: make: *** [Makefile:248: __sub-make] Error 2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-private-stack-nmi-20261010-02/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-private-stack-nmi-20261010-02.tar.gz.001.csv](px3-private-stack-nmi-20261010-02.tar.gz.001.csv).
