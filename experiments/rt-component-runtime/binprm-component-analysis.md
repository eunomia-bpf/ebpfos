# Linux exec argument limits as a replaceable component

The runtime now loads, links and switches the original Linux
`bprm_stack_limits` against a retained, exact **408-byte `linux_binprm`**
record. All eight separate native/eBPF KVM guests pass. Each primary guest
executes **144** original calls, including **55** errors, and eight switches
with an old call still executing. Complete record and control histories match.
This adds a fifth privately exercised BusyBox-path original; live Linux exec
replacement remains untested.

## Choice and source boundary

The completed WK `wk-20261013T184705Z` per-function row **13026** is compiled,
own-body admitted and closure-complete, with no callees, indirect calls or
assembly. The canonical BusyBox trace records **seven** events in
`kernel-src/fs/exec.c`. [Selection CSV](binprm-component-selection.csv) retains
both rows. Linux `do_execveat_common` and `kernel_execve` call the function to
reserve argument/environment pointer space and set the argument-string stack
boundary before copying strings. It owns the `argmin` field, retains it on
`-E2BIG`, and provides a small original writer with real Linux callers. Its
single-record interface can use the existing runtime immediately. More complex
inode, list and RCU components still require their pointer/reference closures.

The first recipe selects only this function from the prepared WK image
`.build/wk-whole-kernel/20261013T221458Z/prepared/linked.bc`. Its selected unit
is **201,148 bytes** and is retained compressed as `source-input.bc.gz`.
The separate native oracle selects the same original from canonical
`linked-ir.bc`, producing **201,072 bytes** before export packaging. The
existing C++ export-ABI tool exposes the private fastcc implementation through
its source C prototype. The original body remains unchanged; version two uses
the existing O3 recipe and distinct entry markers. The source C wrappers and
full native IR remain in compressed evidence. No whole-image batch runs.

[binprm_component.c](binprm_component.c) initializes caller inputs (`p`, counts
and stack resource limits), calls the original function directly, and reports
its status and retained boundary. It does not reimplement Linux's calculation.
[binprm_control.cpp](binprm_control.cpp) prepares ELF/BTF objects and supplies
observations; the existing [C owner](entry_set_runtime.c) executes the loading,
selection, drain, publication, rollback and removal policies through the
project's own compiler pipeline. The native oracle executes the same C policy
and the separate original native body. It loads BPF descriptors only to test
reference ownership; source calls execute natively there. Product calls use
verified eBPF, with no native implementation bridge.

The existing C++ `write_contract.cpp --audit-only` generates the full record
from canonical BTF, including its pointer fields, bitfields, nested resource
limits and 256-byte buffer. Its generated header and audit output are retained;
the audit IR is never used as product source. C static assertions check source
extent and relevant offsets. [Layout CSV](binprm-component-layout.csv) records
`argmin=16`, `p=32`, `argc=88`, `envc=92` and `rlim_stack=136`. Unused fields
remain zero in this private fixture; no native pointer objects are imported.

## Loading, switching and effects

Each version is one BPF object with four function records: entry, diagnostic
hold callback, C export and original implementation. Source calls bind by
symbol and checked BTF type before stock loading. The runtime selects by entry
symbol, prototype and versions of the request, owned record and hold record.
A deliberately wrong owned-layout version refuses before publication. The
nine loaded programs have distinct actual kernel program IDs and share one
owned map ID. Both versions use **144 instruction slots**.

After sixteen ordinary BusyBox-produced inputs, a source call completes its
calculation but remains executing in its old entry. The diagnostic hold uses
the existing bounded loop helper; timeout is a test failure. Closing affected
entries makes scanning, publication and old descriptor release return busy;
a fresh entry refuses. Only actual return releases the old holder. A second
registration update deliberately fails after the first update; the compiled
ledger restores both old targets and keeps entries closed. Rebuilding the
ledger and taking a fresh drain permit publication of both targets together.
The complete 408-byte record survives the failed and successful publication.
A fresh source call runs in the new version before old code closes. All old
calls retain equal before/after markers; no call crosses versions.

The original function performs no callback, timer, work or operations-table
registrations. This step measures the runtime's two registered source entries,
with their existing inverses, rebinding and final removal. It does not claim a
Linux exec subsystem effect inventory. Final removal clears both routes and
references. Closed descriptors return `EBADF` before object cleanup. This
observes descriptor release, not physical code or map reclamation.

Per primary guest: nine loads, closes and publications; 144 source calls;
eight held calls; 49 expected lifecycle refusals; eight partial registration
rollbacks; **zero failures**. [Ownership](binprm-component-ownership.csv),
[effects](binprm-component-effects.csv) and
[entry histories](binprm-component-entries.csv) retain 34 complete control/
owned-record observations, 136 ledger rows and 288 entry/return rows. Only
physical descriptor numbers are normalized in the compared control prefix.

The inputs cover eight stack limits (zero, small, large and maximum unsigned
long), twelve count pairs, zero and negative counts, pointer-space exhaustion,
a low stack pointer and maximum unsigned pointer arithmetic. There are
**89 successes, 24 negative-count errors, 18 pointer-reservation errors and
13 low-stack-pointer errors**. The report checks the complete owned bytes,
including untouched fields and padding, and the source calculation's scalar
relation. Errors preserve the preceding `argmin`; successful calls change only
that source-owned result after caller input initialization. The primary safety
and behavior comparison remains the separate native Linux execution. These
finite inputs and schedules are not a proof of all exec states or concurrency.

## Runs, correction and regression

Raw output remains compressed and untracked:

- [rt-binprm-component-20261013-01](../../results/rt-binprm-component-20261013-01/):
  first native/eBPF pair passes; selects the single prepared original.
- [rt-binprm-component-20261014-02](../../results/rt-binprm-component-20261014-02/):
  final recipe pair passes, reading the first run's compressed selected unit.
- [rt-binprm-wheel-regression-20261013-01](../../results/rt-binprm-wheel-regression-20261013-01/):
  first separate preceding prepared-withdrawal wheel pair passes.
- [rt-binprm-wheel-regression-20261014-02](../../results/rt-binprm-wheel-regression-20261014-02/):
  final recipe wheel pair passes. Both regression pairs retain all thirteen
  complete histories and all five admitted executable sections from
  `rt-wheel-prepared-abort-20261013-01`.

Inspection after the first passing pair found that the orchestration reused
`selected` for a boolean family choice and a nonempty unit list. Allowed runs
happened to take the same branches because both are true; they did not fail.
The final recipe uses `selected_units` for lists and retains the boolean.
It also records the prepared image for the binprm family. Actual first contexts
and recipe snapshots remain unchanged. Fresh pairs test the corrected recipe;
complete primary streams, selected source/native IR, generated record, contracts
and all five executables remain identical. The
[existing shadowed-variable lesson](../../archive/lessons/generator-variable-shadowing.md)
records this recurrence.

Two report diagnostics are retained explicitly: the first primary's
`report-diagnostic.log.gz` shows that using its old recipe as the final recipe
input fails the source-snapshot assertion after the state comparisons pass;
the final regression's `early-report.log.gz` shows a report started before
compiled output extraction, when its cases stream was still absent. Correct
final inputs and completed guest output allow extraction without source or
execution changes. Neither is a guest or compiler failure.

[extract_binprm.py](extract_binprm.py) emits sixteen adjacent CSVs, largest
**148,406 bytes**, with **62 comparisons**: twelve complete primary streams,
26 complete wheel regression/retained streams, fifteen unchanged executable
comparisons, two unchanged BusyBox producers, and seven exact source/native/
layout/contract comparisons. The final tested component C/header, controller
and orchestration snapshots match committed source. All four `work.tar.gz`
archives retain builds; expanded work directories are removed only after
archiving. No canonical IR, BTF or kernel image is copied.

## Admission, timing and remaining work

All eight guests use the existing four-vCPU/1 GiB KVM L1 image in place:
Linux **7.1.8 #6 SMP PREEMPT**, Clang/LLD **18.1.3**, image SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Fresh runtime C uses the retained project compiler and lowering stages from
`rt-vm-registered-direct-20261013-02`, not the concurrently changing compiler.
[Contexts](binprm-component-context.csv) and
[verifier CSV](binprm-component-verifier.csv) retain their identities and actual
logs. The compiled manager takes **4,990** verifier work; the two components
**1,583/1,578**, against unchanged **1,000,000** limits. No new KOperation,
L1 primitive, native-set entry or verifier rule is introduced.

Medians over eight switches in the final primary pair:

| Operation | Separate native oracle | Compiled runtime |
|---|---:|---:|
| Preparation/loading/selection | 79.261 ms | 50.738 ms |
| Entry publication | 1.495 us | 14.136 us |
| Detached descriptor retirement | 73.896 us | 105.801 us |
| Ordinary source entry, 128 calls | 0.665 us | 2.390 us |

[Timing CSV](binprm-component-timings.csv) retains both first and final pairs
and regressions. Publication ends before observation output. The source body
and export gain no switch lookup, scan or counter; holder accounting stays
at the entry boundary. Ordinary timing measures the fixture entry and source
call, excluding the separate entry-owner operations; compiled timing includes
`BPF_PROG_TEST_RUN`. Clocks, management transport and scheduling remain.
These observations do not establish zero total boundary cost, an isolated call
cost, a speed ranking or a latency bound.

Kernel traces observe **1,083/1,269** original limit calculations during the
final native/compiled BusyBox work. Those calls execute in the native workload
kernel and are separate from private component calls. WK stays at its measured
**60/1,012** admitted BusyBox closures, 80% target 810, gap 750; RT earns no
additional admission or live-route credit. Privately exercised originals grow
from four to **five**, and live replacement remains zero. Full exec caller/
record/reference/argument-copy closure, original caller routing, owned-layout
relayout/migration with all users, executing continuations, source effect
inventory, bootstrap/runtime self-replacement and physical reclamation remain
open. The completed wheel's private layout, input and rollback work remains
intact and does not establish those exec obligations.
