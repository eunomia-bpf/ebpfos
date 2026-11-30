# A passing end record can outlive missing case records

A guest can finish every operation successfully while its finite printk
ring overwrites earlier per-case evidence. A valid exported archive and
zero exit cannot recover records lost before export. [Observed loss](../../experiments/proto/archive/native-abi/cmpxchg16b-alignment-faults/analysis.md).

## What happened

On 2026-10-10, [bd33daa6](https://github.com/eunomia-bpf/ebpfos/commit/bd33daa629faec296a5b80504258803b4d5434b3)
published both the incomplete and complete runs below.

The [native CMPXCHG16B control](../../experiments/proto/archive/native-abi/cmpxchg16b-alignment-faults/analysis.md)
completed 512 operations and reported zero fixture failures in
`results/px3-cmpxchg16b-alignment-faults-20261010-01/`. The guest exited zero
and its original log archive passed its full gzip checksum. Nevertheless,
its kernel log begins at task-mode-1 trial 0: the setup and all 64 earlier
task-mode-0 observations had already been overwritten. Only 448 individual
cases survived. The retained kernel log is 260,517 bytes.

The image has `CONFIG_LOG_BUF_SHIFT=18`, a default 256 KiB printk ring.
Saving `dmesg` only after all trials preserves the ring's remaining tail;
compressing that tail does not restore overwritten records. Suppressing
console printk likewise does not enlarge the ring. This loss occurred
before artifact export, separately from serial archive corruption.

The runner repeated the unchanged module with the existing image and
`log_buf_len=1M`. Raw
`results/px3-cmpxchg16b-alignment-faults-20261010-02/` retains setup, all 512
cases and the same end counts with no fixture failures. Its kernel log is
321,619 bytes. The image-revision
[kernel parameter documentation](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/Documentation/admin-guide/kernel-parameters.txt)
describes the printk-buffer size parameter; it changes measurement storage,
not verifier budgets or operation semantics. The second archive separately
needed recovery of one exact shutdown insertion; its original error and
bytes remain recorded.

The adjacent [CSV](../../experiments/proto/archive/native-abi/cmpxchg16b-alignment-faults/measurements.csv)
retains every surviving record, the first run's explicit 512 reported / 448
retained disagreement, and the complete second run. Invocation zero in the
first extract means the setup record was absent; it does not invent an
initialization sequence. Missing observations are not filled from the end
counter. Both directories have committed analysis in the prototype README
and remain compressed.

The compiler experiment needs enough log capacity for its actual records,
or an incremental collection method. Comparing the end count with retained
case records catches this observed evidence loss. A zero guest exit and
valid transport checksum alone establish neither complete observations nor
the missing cases' individual outcomes. This is an orchestration lesson;
no product change or whole-image batch was needed.

## Root cause

Saving `dmesg` after the trials read a bounded ring whose earlier records
were already overwritten. The observed 512 reported versus 448 retained
disagreement is evidence loss, not failed operations or transport damage.
The first complete gzip checksum covers only the surviving log. The second
run's separate serial insertion is a different failure and remains retained.
[Both run analyses and extraction](../../experiments/proto/archive/native-abi/cmpxchg16b-alignment-faults/analysis.md).

## Options and trade-offs

Saving only the final ring is cheap but can lose individual results.
Suppressing console output changes export traffic, not ring capacity.
Reconstructing cases from totals would invent unobserved outcomes. Enlarging
the existing boot-time printk ring costs guest memory and preserves the
actual records without changing Linux operation semantics or verifier limits;
the unchanged-module repeat demonstrates that choice here. Incremental
collection could reduce retention pressure but needs reliable draining and
transport and was not tested. [Actual parameter, sizes and results](../../experiments/proto/archive/native-abi/cmpxchg16b-alignment-faults/analysis.md).

The larger-ring repeat does not repair the first run's missing 64 cases.
The CSV retains both their absence and all surviving observations. Reporting
that scope costs analysis effort but keeps the evidence usable for compiler
comparisons under [design Measurement](../../docs/design.md); no runtime speedup or
product compiler rule follows.

## Decision and rule location

The prototype's [runner and extract-only procedure](../../experiments/proto/archive/native-abi/cmpxchg16b-alignment-faults/analysis.md)
use `log_buf_len=1M` and compare retained cases with reported totals. This
addresses the observed evidence loss rather than adding a product gate.
[AGENTS.md Execution evidence](../../AGENTS.md) owns honest outcomes,
analysis/CSV publication and raw retention; both original attempts remain.

## Notice it early

Check that setup, first case, every matrix member and final totals survived
before trusting exit status or a transport checksum. Size or drain logging
for the actual per-case volume. Keep overwrite loss separate from later
base64/gzip corruption, and rerun only when missing observations are needed,
without filling them from summary counters. [Retained loss row and complete repeat](../../experiments/proto/archive/native-abi/cmpxchg16b-alignment-faults/measurements.csv).

## Related lessons

[CMPXCHG16B results](cmpxchg16b-alignment-versus-comparison.md), [interleaved serial records](interleaved-serial-records.md),
[bounded previews](bounded-log-previews.md), [verifier log capacity](px2-verifier-log-capacity.md).

The [October27 V sixteen-cycle migration run/CSVs](../../experiments/v-linking/console-execution-20261027/analysis.md) repeats this loss with a 128-KiB image ring. All 64 controller-policy rows survive, but the kernel log begins inside the run: only 2,683 assertions and 50 of the expected 98 getter-progress rows remain. Preserve that attempt as incomplete, without reconstructing its prefix from controller success. The same modules/controller repeat on the same image with `log_buf_len=1M`, retaining the full boot/setup prefix, all 5,270 assertions and all 98 progress rows. Only the complete repeat supplies the published assertion/iteration totals; the observer buffer changes no verifier limit or Linux-body semantics.
