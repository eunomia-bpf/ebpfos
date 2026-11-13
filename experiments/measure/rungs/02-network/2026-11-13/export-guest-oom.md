# 02-network export guest: measured memory and the OOM evidence

Raw: `raw/verification-kvm/batch-00{1,9}/run-output.tar.gz` in the shared tree,
written by job 572 (commit `919843204f`). Each row is the guest's own kernel log,
its `export.stderr`, and its exit status.

| batch | MemTotal (pages) | MemTotal MiB | load workers | oom-killer invocations | processes killed | peak slab_unreclaimable MiB | peak unevictable MiB | export rc |
|---|---|---|---|---|---|---|---|---|
| batch-001 | 1048446 | 4095 | 4 | 25 | 26 | 923 | 592 | 1 |
| batch-009 | 1048446 | 4095 | 4 | 24 | 25 | 898 | 537 | 1 |

Both guests were configured with `memory_mib=4096` and ran four in-guest load
workers (`export load workers: 4`, one `image_export` fork each) with no swap.
`MemTotal` is 1,048,446 pages = 4095 MiB, so a 4 GiB nominal guest yields an
integer GiB floor of 3 — the cap `c10c65640c` (now `9dfaf18f60` on `origin/main`,
`runtime/aot/image_export.c`) therefore reduces four workers to three in exactly
these guests, and leaves a guest with more RAM at its requested width.

The killer fired 25 and 24 times, always on `image_export`, always
`constraint=CONSTRAINT_NONE`: the memory is kernel-side (peak
`slab_unreclaimable` 923 / 898 MiB plus 592 / 537 MiB unevictable), charged to
the guest, and each concurrent load multiplies it. An RSS-based worker count on
the host cannot see this; only the guest's own RAM bounds it.

The two lost loads were `acpi_ps_update_parameter_list` (`entry-1778`, batch-001)
and `unregister_tracepoint_module_notifier` (`entry-665`, batch-009), both recorded
`load worker ended during this load (signal 9)`, tier `pipeline_bug`, errno -62.
They are infrastructure failures, not verdicts, so the incremental export path
reruns them (the rebuilt `image_export` changes every object's `driver` input).

This is a resource heuristic, not a claim that every verifier case fits in one
GiB: the cap keeps the guest inside its own memory, and a batch that still
reaches the killer leaves the same recorded evidence.

## The two lost loads, by name

| batch | function | program | tier recorded | errno | recorded reason |
|---|---|---|---|---|---|
| batch-001 | `acpi_ps_update_parameter_list` | `entry-1778` | `pipeline_bug` | -62 | load worker ended during this load (signal 9) |
| batch-009 | `unregister_tracepoint_module_notifier` | `entry-665` | `pipeline_bug` | -62 | load worker ended during this load (signal 9) |

Both loaded inside a worker that the guest's OOM killer took; the loader
retries an original load once and marks the second loss `trusted` with
`-ETIME`. Here the loss surfaced as `pipeline_bug` (errno -62) because the
retry itself was also killed. Only these two rows in the whole network export
carry `pipeline_bug`.

## The other three failures are verdicts, not infrastructure

| batch | function | errno | reason (first line) | class |
|---|---|---|---|---|
| batch-003 | `futex_unlock_pi` | -14 | AOT export errno 14 | export (EFAULT at the JIT object writer) |
| batch-005 | `check_kfunc_call` | -12 | recursive call from `btf_field_ranges()` to itself | `call_structure` |
| batch-007 | `futex_wake_op` | -524 | `func#0 relies on verifier option C` … then `R6 !read_ok` | `register_initialization` |

`futex_wake_op`'s record leads with the admission notes because the option
lines precede the rejecting line in the same verifier log; the terminating
cause is the `R6 !read_ok` line, which is what the class table uses
(`tools/eval/whole_image/verifier_diagnostics.py`, `verifier_failure`). The
record is the guest's own text, unmodified, so it stays a note-shaped reason
here and a `register_initialization` verdict in the class table.
