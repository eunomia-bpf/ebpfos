# p-caller-configured-20261010.tar.gz

Recorded 2026-10-10 from `results/p-caller-configured-20261010.tar.gz`. Run date 2026-10-10 (name); workstream P; stored allocation 1,241,088 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/configured-machine-features.md](../../../docs/lessons/configured-machine-features.md):

> Caller-register analysis missed 11 configured `rep_stos_alternative` CALLs; configured-only analysis then lost an inactive `__clear_pages_unrolled` prototype proof.
> Retaining both proofs gives one lifted-body gain and no losses; BPF aggregate-return codegen remains open. The rule remains Design P1/P4.
> Evidence: `results/p-caller-configured-20261010.tar.gz`, nine host controls and 1,024 separate native/eBPF KVM pairs, zero differences.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-caller-configured-20261010/configured-host-final.log`: test_fixed_alternative_call_rebinds_only_a_configured_bare_call (__main__.ConfiguredCFG.test_fixed_alternative_call_rebinds_only_a_configured_bare_call) ... FAIL
- `p-caller-configured-20261010/configured-host-final.log`: test_replacement_call_has_its_own_incoming_register_state (__main__.ConfiguredCFG.test_replacement_call_has_its_own_incoming_register_state) ... FAIL
- `p-caller-configured-20261010/configured-host-final.log`: FAIL: test_fixed_alternative_call_rebinds_only_a_configured_bare_call (__main__.ConfiguredCFG.test_fixed_alternative_call_rebinds_only_a_configured_bare_call)
- `p-caller-configured-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2
- `p-caller-configured-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_2=2
- `p-caller-configured-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 108 regular files and read 77 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-caller-configured-20261010/caller-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-caller-configured-20261010/configured-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-caller-configured-20261010.tar.gz.001.csv](p-caller-configured-20261010.tar.gz.001.csv).
