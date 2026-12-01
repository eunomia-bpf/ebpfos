# p-guest-consumers-20261012.tar.gz

Recorded 2026-10-10 from `results/p-guest-consumers-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/p-inline-asm/guest-consumers-20261012.md](../../archive/experiments/p-inline-asm/guest-consumers-20261012.md):

> # Remaining guest consumers
>
> Raw: `results/p-guest-consumers-20261012/` (gzip throughout).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---:|---|
> | Shared owned launcher in ten U/V/SC and typed-memory/store consumers | 0 claimed | Transport KVM: timeout 20.061 s; controller SIGKILL, zero survivors; power-off request and host reclamation 7.159 s |
> | Read final serial after guest exit; record actual host reclamation | 0 claimed | Host only: four actual collection tails, failing before / passing after |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-guest-consumers-20261012/early-exit-extractor-initial.log.gz`: test_completed_output_survives_early_guest_exit (__main__.ConsumerCompletion.test_completed_output_survives_early_guest_exit) (consumer='experiments/v-verifier/run-list-closures.py') ... FAIL
- `p-guest-consumers-20261012/early-exit-extractor-initial.log.gz`: ERROR: test_completed_output_survives_early_guest_exit (__main__.ConsumerCompletion.test_completed_output_survives_early_guest_exit) (consumer='experiments/v-verifier/closure_fixture_kvm.py')
- `p-guest-consumers-20261012/kvm-controller.log.gz`: {"mode": "poweroff", "rc": 0, "seconds": 7.159, "argv": ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", "512", "-smp", "1", "-kernel", "/workspaces/canonical/20261006-2d3e88d9f/image.bzImage", "-initrd", "/workspaces/repository/.build/p-guest-consumers-20261012/kvm/poweroff.gz", "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"], "ready": true, "guest_memory_mb": 512, "host_reclaimed": true}
- `p-guest-consumers-20261012/kvm-controller.log.gz`: {"mode": "timeout", "rc": 124, "seconds": 20.061, "argv": ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", "512", "-smp", "1", "-kernel", "/workspaces/canonical/20261006-2d3e88d9f/image.bzImage", "-initrd", "/workspaces/repository/.build/p-guest-consumers-20261012/kvm/timeout.gz", "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"], "ready": true, "guest_memory_mb": 512, "host_reclaimed": false}
- `p-guest-consumers-20261012/kvm-controller.log.gz`: {"mode": "controller-death", "rc": -9, "seconds": 1.054, "argv": ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", "512", "-smp", "1", "-kernel", "/workspaces/canonical/20261006-2d3e88d9f/image.bzImage", "-initrd", "/workspaces/repository/.build/p-guest-consumers-20261012/kvm/controller-death.gz", "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"], "ready": true, "guest_memory_mb": 512, "host_reclaimed": false, "guest_pid": 3157937, "timeout_pid": 3157936, "controller_pid": 3157935, "survivors": 0}
- `p-guest-consumers-20261012/early-exit-before.log.gz`: FAIL: test_completed_output_survives_early_guest_exit (__main__.ConsumerCompletion.test_completed_output_survives_early_guest_exit) (consumer='experiments/v-verifier/run-list-closures.py')
- `p-guest-consumers-20261012/early-exit-before.log.gz`: AssertionError: False is not true
- `p-guest-consumers-20261012/early-exit-before.log.gz`: FAILED (failures=1, errors=3)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 18 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-guest-consumers-20261012/scoped-sources-before-completion.json.gz: scalar archive/experiments/u-imports/run-write-closures.py too large for a key-data record
- p-guest-consumers-20261012/scoped-sources-before-completion.json.gz: scalar experiments/v-verifier/run-list-closures.py too large for a key-data record
- p-guest-consumers-20261012/scoped-sources-before-completion.json.gz: scalar experiments/v-verifier/run-scalar-differential.py too large for a key-data record
- p-guest-consumers-20261012/scoped-sources.json.gz: scalar archive/experiments/u-imports/run-write-closures.py too large for a key-data record
- p-guest-consumers-20261012/scoped-sources.json.gz: scalar experiments/v-verifier/run-list-closures.py too large for a key-data record
- p-guest-consumers-20261012/scoped-sources.json.gz: scalar experiments/v-verifier/run-scalar-differential.py too large for a key-data record

CSV extracts: [p-guest-consumers-20261012.tar.gz.001.csv](p-guest-consumers-20261012.tar.gz.001.csv).
