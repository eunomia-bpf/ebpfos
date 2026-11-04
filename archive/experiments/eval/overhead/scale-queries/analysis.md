# Query wrappers: preserving native user-address faults

The completed comparison adds **five real-entry body prices**: eight KVM
boots and 120 checked workload windows pass in both run orders, retaining
7,680 samples with no observer recursion misses, unmatched returns, migrations
or read failures. Current coverage becomes **204/274 common body comparisons,
208 sampled and 215 active**, with 70 body prices still missing. Two further
names have separate suspended wall comparisons. These counts are unions across
different images and replacement sets. [Every function](scale-functions.csv),
[repeats](scale-function-repeats.csv), [counters](scale-counter-totals.csv).

The group-count query is the largest ordinary proportional addition:
256-call windows rise from 50.529→73.244 ns and 50.508→75.199 ns, adding
22.715/24.691 ns per request. Observed body medians are 30→50 ns in both
repeats. Its root grows 40→50 instructions and 127→193 bytes, but that root
also allocates/initializes **56 bytes of loop state** and calls a generated
group even on this zero-size query. The group calls the generated callback,
which handles the first state and finishes without copying groups. The full
generated graph excluding the load-test stub is 296 instructions/1,050 bytes:
root, two generated loop functions and two checked-read helpers. Root-only
counts miss that work. [Generated bodies](group-generated-bodies.csv),
[root counts](scale-code-counts.csv), [transfers](scale-code-edges.csv).

The valid credential queries add 5.510–5.859 ns per ordinary 256-call request.
Their roots grow 32→126 instructions and 118→469 bytes, retaining three actual
pointer guards and three user-write boundaries. Their observed valid-output
body medians round to 80→80 ns. NULL-output credential faults add
14.941–28.320 ns per ordinary request; the time output fault adds
18.828/26.857 ns. The fault path includes actual native user-access recovery,
so the whole difference is not a cost per check. getcpu omitting both outputs
adds 1.838/1.855 ns per request despite rounded 30→30 ns body medians; its
root grows 24→58 instructions with a frame guard. Its two static user-write
boundaries do not execute on this fixture. No other root has saved loop state.
[Ordinary request prices](scale-syscall-costs.csv),
[42 exact fixture/body joins](scale-syscall-fixture-body.csv).

Probe-free compiled/native workload ratios are 1.016–1.143 for BusyBox,
1.101–1.110 for files, 1.044–1.152 for pipes, 1.052–1.099 for process creation
and 0.951–1.026 for the syscall command. These partial-kernel profiles do not
price a completed compiled OS. Most ordinary workload functions remain native;
variation outside these five bodies is not assigned to compiler checks.
The request command includes 35 native-control fixtures and seven eligible
fixtures: 1,290,240 timed calls total, 215,040 eligible, 107,520 under compiled
selection. All returns/errors and output bytes agree. All arm/window/CPU and
first-five syscall words are matched, with the fixed page checked separately.
Mutable kernel state and internal clock reads are not equated. Both forms use
the same monotonic clock and verified TSC clocksource in separate boots.
Body probes include observation work and exclude dispatch; empty loops and
observer disturbance are retained without subtracting them into a price.
[Workloads](scale-workload-ratios.csv), [observer cost](scale-observer-cost.csv).

The selected five previously unpriced real entries are getcpu, getgroups, getresgid,
getresuid and time. The first compiled task pilot exposes a correctness bug:
`getresuid(NULL, NULL, NULL)` reaches a compiler-inserted invalid-instruction
trap, whereas the separate native guest returns `EFAULT`. The failed compiled
boot contributes no passing timing window. The native pilot completes five
windows. [Run stops](runtime-stops.csv), [selected functions](scope.csv).

The native user-write helper's actual image BTF marks the destination as
`arg:address`: it consumes the user address bits and handles access failure.
The NULL pass incorrectly classified that argument as a mandatory kernel
pointer. The generic repair honors this existing address contract. It removes
no guard from an actual kernel-pointer dereference and grants no non-NULL fact
to later uses. No function-name case, source annotation, native registration,
kernel change or verifier relaxation is added. Annotation count: **0**.

Two matched four-source admission KVM runs use freshly built before/after NULL
passes with identical committed headers and other tools. Both admit all four
wrappers. Their original sources match; the before-version prepared objects
also match the faulting pilot's objects byte for byte. getresuid/getresgid each
lose three incorrect user-address guards, retaining three guards on actual
frame/task/credential memory. getcpu loses two, retaining its frame guard.
getgroups is byte identical. [Matched compiler comparison](null-comparison.csv).

Seven new compiler controls check unknown, literal-NULL and joined address
inputs, mandatory kernel pointers, and real pointer uses after address calls.
All pass; a later load or kernel-pointer call still receives its own guard.
The existing 26 ordinary, five scope, eight iterator, six undefined-input
refusal and two unobserved controls also pass, including the existing three
explicit select/cyclic-PHI cases. Repetition inserts no guards and leaves the
IR unchanged. These host controls are not execution evidence.

Four repaired KVM pilot arms pass **20 complete workload windows**, with
native Linux booted separately. All five compiled entries execute and restore
to native. The 42 syscall fixtures include NULL credential outputs (`EFAULT`),
valid twelve-byte credential outputs, omitted getcpu outputs, a group-count
query and an invalid time output (`EFAULT`). The fixed user page is checked
outside each timed batch: the credential output bytes become zero and every
other byte stays 37, then the page is restored. All return/error and ordinary
BusyBox, file, pipe and process checks pass. The pilot retains 1,280 body
samples with zero observer recursion losses and five common-function joins.
[Pilot counts](pilot-summary.csv). Pilot timings are excluded from the main
comparison above.

Having two fixtures for each credential query also exposes a report-count
bug: the minimum compiled-entry count included only one fixture's 64 warmups.
The reader now counts warmups per fixture. A control removes exactly the
second fixture's 64 warmups, leaving retained samples intact; the reader
refuses that incomplete evidence. All 49 report-test invocations pass,
covering 22 distinct controls; five compressed input/control archives pass
full member readback.

## Image and source attempts

The task-catalog image refuses the three credential/group graphs at source
layout matching and refuses getcpu/time's native user-write helpers at load.
The matching WK image compiles, admits and prepares all five, but its task
pilot stops before any workload because the task-view service is absent.
An eleven-image read-only audit distinguishes BTF declarations from actual
helper registration-set membership; it does not prove load permission in a
particular context. Existing RT images combine task views with the registered
user-write helpers. No image is rebuilt or copied.
[All source/load outcomes](source-outcomes.csv), [image capabilities](image-capabilities.csv).

On the retained RT image, configured Linux C produces four admitted wrappers.
Its time body calls an unregistered `ktime_get_real_seconds` and remains
refused. The retained WK time source instead contains the original clock read;
retargeting that selected unit admits it on the same RT image. This source
recipe distinction remains explicit. After the repair it is compiled and
admitted again with the candidate pass. Seven admission KVM boots cover these
source attempts and the matched compiler comparison; admissions are separate
from workload timing.

Raw is `results/u-overhead-queries-20261019/`: `source/`, `same-image/`,
`rt-configured/`, `rt-time/`, `null-before/`, `null-after/`, `time-after/`,
the refused `pilot/`, the faulting `rt-pilot/`, the repaired `fixed-pilot/`
and the longer `primary/`. `null-derived-inputs.zip`
retains only the selected original/prepared IR, ELF objects and field authority;
`null-compiler-controls.tar.gz` retains both rebuilt plugins, their relative
source dependencies and compiler-control output. The orchestration snapshot,
commands, raw verifier output, failed guest output and image-query receipts
are compressed alongside them. Initial source-archive lookup and compiler-test
assertion setup failures are retained; neither caused a kernel result.
The actual compiler is LLVM 18.1.3/BPF. The inherited L1 Linux 7.1.8 image has
the approved typed-store/global-call checks, existing registrations and
unchanged 2,048-subprogram/one-million-instruction limits. Containing WK
acceptance is pending; no whole-image batch was run.

The main report's 22 tables replay byte for byte; all 40 native/JIT roots and
20 group/helper body copies are inspected. The attribution's 64 rows equal
their source repeat tables and all 70 remaining names retain their 293
recorded outcomes. Three additional consumed/report archives pass CRC.
[Readback](readback.csv). `comparison-inputs.zip` freezes the reader modules,
selected code text, current tables and all attribution/remaining source tables.
The initial graph-extract command treated a command-log filename as a boot
directory; filtering actual directories fixes that host-only readback error.
