# m2-v-static-stack-pinned-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-v-static-stack-pinned-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M2; stored allocation 519,028,736 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-f696-round-detail.md](../../../docs/history/m2-busybox-f696-round-detail.md):

> - `abf46c7e3d80` (per-function cut, pass `b691a79765ff`, driver `418a1799934c`, preflight off, sections on, guest features `b10f15f42304`): compiled **868/1031**, stock verified **146/1031** (ordinary 868/146; dead-entry retry +0/+0); vs prior +0 compiled / +0 verified; first failures: verifier_pointer_type=413, verifier_invalid_access=72, unmapped_inline_asm=70, libbpf_open_failed=70, verifier_unknown_opcode=65, verifier_reject=44, unresolved_external_btf=39, llvm_error=25, backend_select=25, libbpf_load_failed=19, codegen_failed=14, bpf_return_abi=10, bpf_call_abi=8, builtin_memcpy=8, entry_failed=3; x86 opcode/section split: none (0 first failures) (all); denied native imports: 361 load cases; static native sites: 3499 in compiled objects, 296 in admitted objects; 9 four-vCPU KVM batches; raw `results/m2-v-static-stack-pinned-20261004/full-paired`. This pinned-image full run uses V's static-stack wrapper with the pre-GS P plugin and matches its paired control root by root: +0 compiled, +0 admitted. A focused 13-root pinned trial also compiled 13/13 and admitted 0, including `alloc_file_pseudo`, which reached a denied native `strlen` call after the stack rewrite. The 869/204 selected cut therefore gains no V object. Composed providers +0 observed; latest separate route remains 25 substituted / 22 exercised / 493 compiled calls (`results/r-official200-route-20261004/final/`), not rerun for this rule. Arena compat isolates; it does not verify.
> - `eaeef4d0be00` (whole closure, pass `eaeef4d0be00`, driver `eaeef4d0`, preflight on, sections on, gues [context excerpt ends]

Recorded command/input/tool observations:

- `m2-v-static-stack-pinned-20261004/full-paired/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-v-static-stack-pinned-20261004/full-paired/guests/4/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-v-static-stack-pinned-20261004/full-paired/guests/5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-v-static-stack-pinned-20261004/full-paired/guests/0/guest.log`: libbpf: failed to find BTF for extern '__ebpfos_packed___get_unmapped_area': -2
- `m2-v-static-stack-pinned-20261004/full-paired/guests/0/guest.log`: OPEN_FAIL -2
- `m2-v-static-stack-pinned-20261004/full-paired/inventory/functions.tsv`: rows=20895
- `m2-v-static-stack-pinned-20261004/full-paired/inventory/functions.tsv`: numeric.internal_calls.count=20895
- `m2-v-static-stack-pinned-20261004/full-paired/inventory/functions.tsv`: numeric.donor_calls.count=20895
- `m2-v-static-stack-pinned-20261004.tar.gz:artifact-counts`: member_bytes=1081309200
- `m2-v-static-stack-pinned-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=32
- `m2-v-static-stack-pinned-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1764

The extract contains 54,143 observation/field/table rows from 197 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 21,571 regular files and read 19,577 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-v-static-stack-pinned-20261004.tar.gz.001.csv](m2-v-static-stack-pinned-20261004.tar.gz.001.csv), [m2-v-static-stack-pinned-20261004.tar.gz.002.csv](m2-v-static-stack-pinned-20261004.tar.gz.002.csv), [m2-v-static-stack-pinned-20261004.tar.gz.003.csv](m2-v-static-stack-pinned-20261004.tar.gz.003.csv), [m2-v-static-stack-pinned-20261004.tar.gz.004.csv](m2-v-static-stack-pinned-20261004.tar.gz.004.csv), [m2-v-static-stack-pinned-20261004.tar.gz.005.csv](m2-v-static-stack-pinned-20261004.tar.gz.005.csv), [m2-v-static-stack-pinned-20261004.tar.gz.006.csv](m2-v-static-stack-pinned-20261004.tar.gz.006.csv), [m2-v-static-stack-pinned-20261004.tar.gz.007.csv](m2-v-static-stack-pinned-20261004.tar.gz.007.csv).
