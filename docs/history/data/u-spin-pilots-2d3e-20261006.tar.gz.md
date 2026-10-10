# u-spin-pilots-2d3e-20261006.tar.gz

Recorded 2026-10-10 from `results/u-spin-pilots-2d3e-20261006.tar.gz`. Run date 2026-10-06 (name); lane U; stored allocation 26,251,264 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-06-effect-idiom-transitional-notes.md](../../../docs/history/2026-10-06-effect-idiom-transitional-notes.md):

> Raw evidence: `results/u-spin-pilots-2d3e-20261006.tar.gz` (control,
> original-function admission/composition, diagnostic verifier logs, generated
> includes, reproducible-driver replay and compiler identities). Active image
> and build cache: `.build/u-effect-active/work/native/kernel-build/`.

Recorded command/input/tool observations:

- `u-spin-pilots-2d3e-20261006/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Tue Oct  6 22:17:16 UTC 2026
- `u-spin-pilots-2d3e-20261006/replay/guest-wire.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 22:32:35 UTC 2026
- `u-spin-pilots-2d3e-20261006/replay/composed/guest-wire.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56754d4f54-nzt58) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 22:32:35 UTC 2026

Observed results (source statements, including failed attempts):

- `u-spin-pilots-2d3e-20261006/replay/composed/guest-wire.log`: COMPOSED_RESULT substituted=0 exercised=0 compiled_calls=0 fallbacks=0 first_divergence=-1
- `u-spin-pilots-2d3e-20261006/replay/composed/guest.log`: COMPOSED_RESULT substituted=0 exercised=0 compiled_calls=0 fallbacks=0 first_divergence=-1
- `u-spin-pilots-2d3e-20261006/guest-wire.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-spin-pilots-2d3e-20261006/guest-wire.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-spin-pilots-2d3e-20261006/replay/guest-wire.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-spin-pilots-2d3e-20261006/whole-0.log`: module_asm_call	trace_event_raw_event_percpu_alloc_percpu_fail	preempt_schedule_notrace_thunk	preempt_schedule_notrace_thunk
- `u-spin-pilots-2d3e-20261006/whole-0.log`: module_asm_call	perf_trace_percpu_alloc_percpu_fail	preempt_schedule_notrace_thunk	preempt_schedule_notrace_thunk
- `u-spin-pilots-2d3e-20261006/whole-0.log`: module_asm_call	input_pass_values	preempt_schedule_thunk	preempt_schedule_thunk

The extract contains 32,242 observation/field/table rows from 96 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 504 regular files and read 316 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- u-spin-pilots-2d3e-20261006/replay/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-spin-pilots-2d3e-20261006/replay/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-spin-pilots-2d3e-20261006/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-spin-pilots-2d3e-20261006/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-spin-pilots-2d3e-20261006/control/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-spin-pilots-2d3e-20261006/control/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-spin-pilots-2d3e-20261006.tar.gz.001.csv](u-spin-pilots-2d3e-20261006.tar.gz.001.csv), [u-spin-pilots-2d3e-20261006.tar.gz.002.csv](u-spin-pilots-2d3e-20261006.tar.gz.002.csv), [u-spin-pilots-2d3e-20261006.tar.gz.003.csv](u-spin-pilots-2d3e-20261006.tar.gz.003.csv), [u-spin-pilots-2d3e-20261006.tar.gz.004.csv](u-spin-pilots-2d3e-20261006.tar.gz.004.csv), [u-spin-pilots-2d3e-20261006.tar.gz.005.csv](u-spin-pilots-2d3e-20261006.tar.gz.005.csv).
