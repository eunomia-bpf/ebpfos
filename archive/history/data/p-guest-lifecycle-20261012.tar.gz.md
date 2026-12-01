# p-guest-lifecycle-20261012.tar.gz

Recorded 2026-10-10 from `results/p-guest-lifecycle-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/p-inline-asm/guest-lifecycle-20261012.md](../../archive/experiments/p-inline-asm/guest-lifecycle-20261012.md):

> # Guest ownership repair, 2026-10-12
>
> Raw: `results/p-guest-lifecycle-20261012/` (retained as the same-name `.tar.gz`
> after publication). Key CSV,
> launcher inventory.
>
> The maintainer reported 23 orphaned guests, 28–62 minutes old, about 20 GB
> held, and 16 single-process OOM kills in an hour. Those incident counts are
> operator evidence, not independently reproduced here.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-guest-lifecycle-20261012/kvm-controls-initial.log`: RuntimeError: controller-death: exit -9, expected (137,)
- `p-guest-lifecycle-20261012/wk-host-controls.log`: test_report_stream_preserves_named_success_in_failed_interleaved_load (test_batch.RawAuditReader.test_report_stream_preserves_named_success_in_failed_interleaved_load) ... ok
- `p-guest-lifecycle-20261012/kvm-controls-initial.log`: {"mode": "poweroff", "rc": 0, "seconds": 6.728, "argv": ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", "512", "-smp", "1", "-kernel", "/workspaces/canonical/20261006-2d3e88d9f/image.bzImage", "-initrd", "/workspaces/repository/.build/p-guest-lifecycle-20261012/poweroff.gz", "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"], "ready": true, "guest_memory_mb": 512}
- `p-guest-lifecycle-20261012/kvm-controls-initial.log`: {"mode": "timeout", "rc": 124, "seconds": 20.096, "argv": ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", "512", "-smp", "1", "-kernel", "/workspaces/canonical/20261006-2d3e88d9f/image.bzImage", "-initrd", "/workspaces/repository/.build/p-guest-lifecycle-20261012/timeout.gz", "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"], "ready": true, "guest_memory_mb": 512}
- `p-guest-lifecycle-20261012/wk-host-controls.log`: test_resume_reuses_prepared_objects_and_real_failure_diagnostics (test_batch.Results.test_resume_reuses_prepared_objects_and_real_failure_diagnostics) ... ok
- `p-guest-lifecycle-20261012/wk-host-controls.log`: test_unavailable_assembly_dependency_keeps_its_failure_owner (test_batch.Results.test_unavailable_assembly_dependency_keeps_its_failure_owner) ... ok
- `p-guest-lifecycle-20261012/wk-host-controls.log`: test_watch_survives_preparation_failure_and_reloads_changed_compiler (test_batch.Results.test_watch_survives_preparation_failure_and_reloads_changed_compiler) ... ok

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 23 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-guest-lifecycle-20261012/key.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-guest-lifecycle-20261012.tar.gz.001.csv](p-guest-lifecycle-20261012.tar.gz.001.csv).
