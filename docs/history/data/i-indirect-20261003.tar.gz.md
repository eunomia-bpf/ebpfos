# i-indirect-20261003.tar.gz

Recorded 2026-10-10 from `results/i-indirect-20261003.tar.gz`. Run date 2026-10-03 (name); lane I; stored allocation 223,420,416 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-999-cohort.md](../../../docs/history/m2-busybox-set-999-cohort.md):

> | Landing / mode | BPF compiled | Stock verifier admitted | First failures and raw evidence |
> | --- | ---: | ---: | --- |
> | `c7172f31fc4a` standard closure, guest features `f8c954dc7b4d` | 260/999 | 101/999 | x86 671, external BTF 75, inline asm 61, pointer type 34, invalid access 31, unknown opcode 12, reject 6, LLVM 3, call ABI 2, libbpf open 1, memcpy 1, backend 1; x86 split, 75-hub table (54 own / 617 callee); `results/m2-canonical-u-c717-20261003` |
> | `677feac12fd3` lane I typed dispatch on frozen control | 276/999 | 109/999 | x86 676, libbpf open 77, inline asm 42, invalid access 38, pointer type 36, reject 8, external BTF 7, LLVM 3, backend 2, libbpf load 1; x86 split, 79-hub table from its frozen control preflight (56 own / 620 callee); `results/i-indirect-20261003/step5` |

Recorded command/input/tool observations:

- `i-indirect-20261003/fixture-full-kvm/guest.log`: Booting from ROM...[    0.000000] Linux version 7.1.8-00253-ge2aef8187f19-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #85 SMP PREEMPT_DYNAMIC Sat Oct  3 20:06:34 UTC 2026
- `i-indirect-20261003/fixture-extracted-query-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00253-ge2aef8187f19-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #85 SMP PREEMPT_DYNAMIC Sat Oct  3 20:06:34 UTC 2026
- `i-indirect-20261003/fixture-nested-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00253-ge2aef8187f19-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #85 SMP PREEMPT_DYNAMIC Sat Oct  3 20:06:34 UTC 2026

Observed results (source statements, including failed attempts):

- `i-indirect-20261003/fixture-kvm/guest.log`: libbpf: failed to find valid kernel BTF
- `i-indirect-20261003/incomplete-step6-full-catalog/indirect-candidates.log`: indirect_candidates	__traceiter_x86_fpu_xstate_check_failed	263	533	type
- `i-indirect-20261003/fixture-full-kvm/guest.log`: [    0.022794] Unknown kernel command line parameters "nokaslr", will be passed to user space.
- `i-indirect-20261003/fixture-full-kvm/guest.log`: [    1.097404] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `i-indirect-20261003/fixture-full-kvm/guest.log`: [    1.102694] busybox (67) used greatest stack depth: 13848 bytes left
- `i-indirect-20261003.tar.gz:artifact-counts`: regular_files=257
- `i-indirect-20261003.tar.gz:artifact-counts`: member_bytes=275083248
- `i-indirect-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2

The extract contains 130,367 observation/field/table rows from 39 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 257 regular files and read 205 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- i-indirect-20261003/incomplete-step6-full-catalog/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-indirect-20261003/step5/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-indirect-20261003.tar.gz.001.csv](i-indirect-20261003.tar.gz.001.csv), [i-indirect-20261003.tar.gz.002.csv](i-indirect-20261003.tar.gz.002.csv), [i-indirect-20261003.tar.gz.003.csv](i-indirect-20261003.tar.gz.003.csv), [i-indirect-20261003.tar.gz.004.csv](i-indirect-20261003.tar.gz.004.csv), [i-indirect-20261003.tar.gz.005.csv](i-indirect-20261003.tar.gz.005.csv), [i-indirect-20261003.tar.gz.006.csv](i-indirect-20261003.tar.gz.006.csv), [i-indirect-20261003.tar.gz.007.csv](i-indirect-20261003.tar.gz.007.csv), [i-indirect-20261003.tar.gz.008.csv](i-indirect-20261003.tar.gz.008.csv), [i-indirect-20261003.tar.gz.009.csv](i-indirect-20261003.tar.gz.009.csv), [i-indirect-20261003.tar.gz.010.csv](i-indirect-20261003.tar.gz.010.csv), [i-indirect-20261003.tar.gz.011.csv](i-indirect-20261003.tar.gz.011.csv), [i-indirect-20261003.tar.gz.012.csv](i-indirect-20261003.tar.gz.012.csv).
