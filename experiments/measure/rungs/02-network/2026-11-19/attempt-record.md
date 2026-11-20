# 02-network 2026-11-19 attempt: record kept outside the generated analysis.md

`analysis.md` in this folder is regenerated wholesale by `tools/eval/measure.py`
(it ends with `(report/'analysis.md').write_text(...)`), so prose written there is
lost the next time the attempt is published with `measure --resume`. These two
sections are kept here instead. The row's own numbers stay in [runs.csv](../runs.csv)
and the generated analysis.

## 2026-11-20T02:47:44Z: source exposure during live task 1620


The coordinator requested a before/after record at the supplied boundary
2026-11-20 02:23 UTC, without rerunning any guest. Read-only host task 1632
captured the surviving per-batch command and serial-file time observations in
[batch-timeline-20261120.csv](batch-timeline-20261120.csv). This is a snapshot
while live task 1620 is still running, not a new measurement or its final row.

| Surviving record window | Batch records |
| --- | ---: |
| Serial capture completed before the boundary | 1850 |
| Command capture written after the boundary | 305 |
| Crosses the boundary or lacks a completed serial capture | 7 |

Command captures span 2026-11-19T23:06:40.637449+00:00 through
2026-11-20T02:46:18.516678+00:00. Each CSV row names the actual arm, batch,
raw directory, file times and the latest tools/runtime change committed by
that command-record time. The sweep's substantive commits in this interval
are `57512deffb` (image-observation and memory-start refusals), `cddff398f6`
(publication policy), `17d003064e` (output gates), `3e82193e5c` (compiler/AOT
preconditions), `13692f992c` (queue gates), and `ca71c2b36b` (live-summary
gates and this read-only exporter). Test-only fixes can also appear in the
CSV's checkout-history field. The six measurement definitions are unchanged.

These bounds do not establish each guest's loaded source revision. Command
capture precedes memory admission, and a serial file is written after its
run. The long-lived Python transaction process started before the sweep and
can retain already-imported code; fresh helper processes can read later
checkout contents. At inspection the staged loader path's file observation
still dated from November 19; that observation alone does not establish its
bytes or source revision. Per-batch loaded commits were not recorded, so the
CSV states `loaded_commit=unrecorded` instead of inferring execution identity
from checkout commit times. Earlier same-path raw overwritten by a retry is
not reconstructed here. Output comparisons and publication receipts retain
their own scope; this timeline supports neither an isolated compiler delta
nor a claim that all post-boundary guests executed all removed checks.

## 2026-11-20T03:15Z: what is in `build/` and what is in `inputs/` (CORE)

Two compiles were run by hand in the shared build tree while this attempt's live
transaction was running. The coordinator requires them on record
(2026-11-20 02:23 UTC), and they decide what the retained `build/` holds.

| What | When | Under which source |
|---|---|---|
| `build/vmlinux`, `build/vmlinux.o` and ~1,300 objects | 01:05-01:10:57 | kernel checkout held the **withdrawn** `39d7b9d172` (`BPF_F_TRUSTED_KERNEL` given `CAP_SYS_MODULE`); restored to `7538567c23` at 02:03 |
| `build/kernel/bpf/syscall.o` | 02:06:49 (863,564 B) | `7538567c23`; so the branch is empty again (`capable(CAP_SYS_MODULE)` count 0) |

So the retained `build/vmlinux` is the **01:10 relink**, built from the
withdrawn pin's `syscall.c`. `build/` was not rebuilt after the pin was
restored: every object except `build/kernel/bpf/syscall.o` predates the
restore, and the restored source differs from the withdrawn one by that one
branch only, so make would relink from those objects unchanged.

`inputs/` was untouched by both compiles and holds what the census and the live
transaction measured: `aot.bzImage` 5,436,416 B at 11-19 20:19:14,
`aot.vmlinux` 141,422,224 B at 20:19:05, `native.bzImage` 4,146,176 B at
20:51:02, `native.vmlinux` 124,870,864 B at 20:50:57. The attempt's
`image-inputs.json` records the *start* of the attempt (native at 07:08), and
the attempt's own boot step relinked Native at 20:50-20:51; every live guest
in both arms booted `inputs/native.bzImage` after that relink. Checked on all
2,493 unit receipts in `live/`: all 2,492 runtime units and the one native unit
name that path, and the units were recorded from 23:06 through 03:15, i.e. all
after the 20:51 relink.

Next build at the final pin, not here: the withdrawn branch is out of the
kernel, so `build/vmlinux` is not the image any later rung should keep as its
own; a queued build relinks it from `inputs/` and `build/` at the pin the job
starts on.
