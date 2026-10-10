# px3-xsetbv-feature-dependencies-20261010-01

Recorded 2026-10-10 from `results/px3-xsetbv-feature-dependencies-20261010-01`. Run date 2026-10-10 (name); lane PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/xsetbv-feature-dependencies/README.md](../../../experiments/proto/xsetbv-feature-dependencies/README.md):

> Raw: `results/px3-xsetbv-feature-dependencies-20261010-01/`, 13 compressed
> files retained. This README is its analysis; measurements.csv
> contains all 228 key rows, 54,043 bytes. Existing guest image read in place:
> `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
> `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
> 2026-10-03 23:25:12 UTC. Frozen headers/source `b809cfaaf37b`; GCC 13.3.0,
> image GNU ld 2.42; QEMU 8.2.2, `-enable-kvm -cpu host -smp 4`, AMD EPYC 7R12;
> host Linux `6.8.0-124-generic`. No canonical IR, BTF or image copied;
> no whole-image batch ran.

Recorded command/input/tool observations:

- `px3-xsetbv-feature-dependencies-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-xsetbv-feature-dependencies-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-xsetbv-feature-dependencies-20261010-01/audit-summary.json.gz`: totals.failures=0
- `px3-xsetbv-feature-dependencies-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.598055] PX3_XSETBV_RESULT cases=224 interrupts=112 gp_cases=128 successes=96 failures=0
- `px3-xsetbv-feature-dependencies-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-xsetbv-feature-dependencies-20261010-01/audit-summary.json.gz`: totals.cases=224
- `px3-xsetbv-feature-dependencies-20261010-01/audit-summary.json.gz`: totals.interrupts=112
- `px3-xsetbv-feature-dependencies-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.597908] PX3_XSETBV_TAIL dirty=1 context=1 slot=6 trial=7 saved=7 observed=7 restored=7 xcr0_after=7 cr4_before=3477232 cr4_after=3477232 armed=6 returned=6 value_errors=0 flag_errors=0 elapsed_ns=18770 wait_ns=566600 context_errors=0 timeout=0
- `px3-xsetbv-feature-dependencies-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.598333] busybox (76) used greatest stack depth: 13488 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px3-xsetbv-feature-dependencies-20261010-01.001.csv](px3-xsetbv-feature-dependencies-20261010-01.001.csv).
