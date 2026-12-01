# m3-tag-contract-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-tag-contract-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M3; stored allocation 450,560 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/m3-components/STATUS.md](../../../docs/history/retired-experiments/m3-components/STATUS.md):

> - Product port complete: E2/P LLVM passes supply structured facts; C++ discovery
>   and libbpf BTF model compute components, field ownership and layout versions.
>   LLVM migration pass emits code. Python only orchestrates/reports/tests.
>   No retired Python generators restored or invoked; no source/IR text parsing.
> - Latest census uses pin `20261006-2d3e88d9f`, matching IR/BTF/ELF.
>   Runner retains the measured list beside the captured pin; replay check passed.
> - Components: 1,608 (unchanged vs previous pin): 1,114 single-source candidates,
>   484 shared/unresolved, 10 table-only. Median/max member functions 2/769.
>   Bound tables 994 (990 typed); unassigned/tied tables 1,633 (unchanged).
>   Typed/unresolved imports 17,138/190 (+8 typed imports).
> - BusyBox: 579/1,012 assigned; 251 multi-component, 433 unassigned.
>   Previous cohort had 564/981: +15 assignments across measured image cohorts.
> - Field publication for U: 9,743 rows (+3), 6,460 candidates,
>   2,409 ambiguous (+3), 874 no-writer. No ambiguous owner selected.
>   Six runtime layout versions change; 3,362 type-name records refresh image
>   bindings. These are analysis candidates, not write authority.
> - Raw census: `results/m3-census-2d3e-20261006.tar.gz`; counts/deltas and input
>   pin in census.json. Large facts/JSON stay in reused `.build/` directories.
> - Removed 428 MiB of obsolete M3 outputs and archived completed results;
>   retained only m3-cpp-port and m3-discovery-inputs under .build.
> - Real Clang IR/BTF regressions previously passed registration, offset bounds,
>   tagged type versions and ambiguity. The native permissio [context excerpt ends]

Recorded command/input/tool observations:

- `m3-tag-contract-20261005/kvm/guest.log`: [    0.000000] Linux version 7.1.8-00274-g94ef8c32f3d5-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #100 SMP PREEMPT_DYNAMIC Sun Oct  4 08:47:45 UTC 2026
- `m3-tag-contract-20261005/kvm/bpf-compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `m3-tag-contract-20261005/discovery-summary.json`: member_functions_per_component.struct:trace_event_raw_bpf_xdp_link_attach_failed=2
- `m3-tag-contract-20261005/discovery-summary.json`: member_functions_per_component.struct:trace_event_raw_mm_vmscan_kswapd_reclaim_fail=2
- `m3-tag-contract-20261005/kvm/qemu-exit-code.txt`: 1
- `m3-tag-contract-20261005/kvm/guest.log`: [    1.068629] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `m3-tag-contract-20261005/kvm/guest.log`: [    1.464441] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `m3-tag-contract-20261005/field-ownership.tsv`: outcomes[9706].reason=ambiguous_source_type
- `m3-tag-contract-20261005/field-ownership.tsv`: outcomes[9707].status=single_source_candidate
- `m3-tag-contract-20261005/field-ownership.tsv`: outcomes[9707].reason=exact_writers_single_source

The extract contains 21,859 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 19 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m3-tag-contract-20261005.tar.gz.001.csv](m3-tag-contract-20261005.tar.gz.001.csv), [m3-tag-contract-20261005.tar.gz.002.csv](m3-tag-contract-20261005.tar.gz.002.csv), [m3-tag-contract-20261005.tar.gz.003.csv](m3-tag-contract-20261005.tar.gz.003.csv).
