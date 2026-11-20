# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261119T201928Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

Image file observations recorded at attempt start (execution is separate evidence):

- `/workspaces/store/trees/edit-loop-native/inputs/aot.bzImage` — 5436416 B, 2026-11-19T20:19:14+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux` — 141422224 B, 2026-11-19T20:19:05+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.bzImage` — 4146176 B, 2026-11-19T07:08:03+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux` — 124870864 B, 2026-11-19T07:07:57+00:00; recorded at attempt start; execution unestablished

| Measure | Definitions |
|---|---:|
| definitions | 26867 |
| compiled | 26867 |
| running_ebpf_from_boot | 26866 |
| verified | unknown |
| live_replaceable | unknown |
| native | 1 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 26866 | 1 | unrecorded verifier rejection | BUG_func; IO_APIC_get_PCI_irq_vector; I_BDEV |

Recorded entries by tier: pipeline_bug 1 trusted_load_ok 26866.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 26866 | BUG_func; IO_APIC_get_PCI_irq_vector; I_BDEV |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The paired AOT workloads match native Linux; this describes the supplied image only.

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
| `build/vmlinux`, `build/vmlinux.o` and the ~1,300 objects rebuilt with them | 01:05-01:10:57 | the kernel checkout held the **withdrawn** `39d7b9d172` (`BPF_F_TRUSTED_KERNEL` given `CAP_SYS_MODULE`), restored to `7538567c23` at 02:03 |
| `build/kernel/bpf/syscall.o` | 02:06:49 (863,564 B, clang 18) | `7538567c23`; recompiled so the branch is empty again (`grep -c capable(CAP_SYS_MODULE)` = 0) |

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
