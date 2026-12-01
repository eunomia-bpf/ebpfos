# p-wrmsr-unchecked-20261012.tar.gz

Recorded 2026-10-10 from `results/p-wrmsr-unchecked-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/wrmsr-unchecked-20261012.md](../../../experiments/p-asm-files/wrmsr-unchecked-20261012.md):

> Raw: `results/p-wrmsr-unchecked-20261012/` (root-level `.tar.gz` after publication); key CSV. LLVM 18.1.3; separate four-vCPU/2-GiB KVM guests, Linux L1 `7.1.8` #5. The private `3fde97bea` source adds published window/type-9 changes and this type-8 rule/native oracle; exact compiler and kernel overlays are retained. Family admission: 103 processed instructions / 433 JIT bytes, unchanged limits. Five type-8 and six existing safe/default methods pass. Publication rebinding reproduces the guest object byte for byte. Raw retains the native-header build, retired extractor path and saved-assertion indentation failures; all corrected before publication. Only the two named source bodies were checked; WK measures its 62 first-failure candidates.

Recorded command/input/tool observations:

- `p-wrmsr-unchecked-20261012/family/bpf-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Mon Oct 12 00:08:11 UTC 2026
- `p-wrmsr-unchecked-20261012/family/native-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Mon Oct 12 00:08:11 UTC 2026

Observed results (source statements, including failed attempts):

- `p-wrmsr-unchecked-20261012/family/bpf-kernel.log`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `p-wrmsr-unchecked-20261012/family/bpf-kernel.log`: unchecked MSR access error: WRMSR to 0xdeadbeef (tried to write 0xabc00001feed0001) at rIP: 0xffffffffa0000220 (bpf_prog_35d46f17d28e14d3_write_closure_driver+0xd8/0x1b1)
- `p-wrmsr-unchecked-20261012/family/bpf-kernel.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-wrmsr-unchecked-20261012/family/bpf-kernel.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-wrmsr-unchecked-20261012/wk-existing-losses.json.gz`: [13].own_body_verdict=not_checked
- `p-wrmsr-unchecked-20261012/wk-existing-losses.json.gz`: [14].own_body_verdict=rejected
- `p-wrmsr-unchecked-20261012/wk-existing-losses.json.gz`: [15].own_body_verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 92 regular files and read 51 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-wrmsr-unchecked-20261012.tar.gz.001.csv](p-wrmsr-unchecked-20261012.tar.gz.001.csv).
