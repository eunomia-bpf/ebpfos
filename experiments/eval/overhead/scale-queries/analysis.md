# Query wrappers: preserving native user-address faults

The next five unpriced real entries are getcpu, getgroups, getresgid,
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
comparison. The longer two-order comparison is recorded separately below
when complete.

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
the refused `pilot/`, and the faulting `rt-pilot/`. `null-derived-inputs.zip`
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
