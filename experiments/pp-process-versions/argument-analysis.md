# Check argument promises before publishing process versions, 2026-10-16

Process-view publication now refuses an export whose verified argument
requirements exceed its native interface. The check runs once during
preparation. It adds nothing to policy calls and changes no verifier, JIT or
budget. Kernel change `d74a8c86a` is pushed before this parent update.
[Publication cases](../../archive/experiments/pp-process-versions/argument-data/argument-publications.csv),
[host cases](../../archive/experiments/pp-process-versions/argument-data/argument-host.csv).

Equal register widths and record layouts do not establish an additional
scalar maximum, byte-count pairing or interior-pointer offset. The cold L1
matcher requires those declarations to match the native BTF interface
exactly; it deliberately does not attempt general contract implication.
It also refuses BPF execution-context/arena requirements and narrowing of
explicit nullable/untrusted inputs. Existing layout, independent-verification
and context-free-call checks remain. Publication still prepares every member
before exposing a file descriptor.

In the final contract KVM guest, three harmless constant-return controls
verify at8 processed instructions each. Both a single-member table and a
mixed table with a valid first member refuse `EPROTOTYPE` for each control.
The existing VMA policy completes1,024 correct calls after every refusal:
6,144 calls preserved. The controls are never invoked natively. The valid
field-reading policy still verifies at18 instructions and publishes.
Raw: `results/pp-argument-controls-20261016-03/`.

The23 host cases cover matching and absent requirements, argument indices,
nullable suffixes, trust, context and unrelated annotations. A separate
272-object census finds269 argument contracts compatible and three CPU-bound
exports whose compiler-derived maxima are absent from native BTF. This is
**argument compatibility only**, not pure-view admission. The existing RT
entry path is unchanged: this new check applies to `open_pure`. Applying it
to RT entries would first require carrying those compiler-derived caller
facts into their interface. [Census](../../archive/experiments/pp-process-versions/argument-data/argument-census.csv), raw
`results/pp-arguments-20261016-01/`.

The final separate native/compiled four-vCPU/2GiB KVM pair passes the existing
process workload with all272 selected shared RT bindings active, including
230 scheduler functions. All272 restore;2,062 entry-byte checks pass and36
compiled BusyBox blocks match the native output. Two capability-free UID1000
BusyBox-launched groups use three memory-policy versions, including the
VMA-field policy. Per guest,96 process updates/776 requests pass392 settled
and384 racing checks, with128 ambiguous races kept ambiguous, plus64MiB of
alias reads. The additional24 field decisions,12 shared-alias and12 private
COW checks pass. Raw: `results/pp-argument-integration-20261016-02/`.
[Shared bindings](../../archive/experiments/pp-process-versions/argument-data/shared-runtime.csv),
[concurrency](../../archive/experiments/pp-process-versions/argument-data/three-outcomes.csv),
[field cases](../../archive/experiments/pp-process-versions/argument-data/field-cases.csv).

The field policy's callback-plus-loop medians are:

| Mapping / address | Native ns/call | Compiled ns/call |
|---|---:|---:|
| Private / unaligned | 3.340 | 2.734 |
| Private / aligned | 3.340 | 2.734 |
| Shared / unaligned | 3.037 | 2.734 |
| Shared / aligned | 3.037 | 5.147 |

Each cell uses256 windows of1,024 calls and one loaded copy. These window
averages are not individual-call tails, syscall costs, a causal speedup or a
measurement of the cold check's cost. The shared host has concurrent lanes.
All tails remain in [the cost CSV](../../archive/experiments/pp-process-versions/argument-data/field-costs.csv).
The60-byte ordinary caller prefix through its existing callback call remains
identical, with no added version lookup or accounting instruction. All272
selected executable sections, source-write tables and native IDs remain
identical after rebase. This is the published272 cohort, not later RT arrivals
or272 individually observed executions. No new shared-function timing study.

The native diagnostic image freezes the previously published RT service
sources and adds only the two changed contract headers, excluding concurrent
uncommitted RT entry changes. PP's three source collectors now retain the
new header. The final reader uses the existing type getter, avoiding a new
unexported dependency for module-based carriers. All74,648 old type records
remain identical in the seed; final linking changes four old DATASEC
coordinates. [Image types](../../archive/experiments/pp-process-versions/argument-data/image-types.csv),
[rebase](../../archive/experiments/pp-process-versions/argument-data/rebase.csv). Actual tools remain Clang/LLVM/LLD18.1.3
and GCC13.3; Linux7.1.8 #6 retains its2,048-subprogram and million-instruction
limits. The memory-policy bodies, verifier rules, JIT and budgets are unchanged; no
whole-image compiler batch runs.
Image raw is `results/pp-argument-image-20261016-03/`; the retained RT type
baseline is `results/rt-export-symbol-20261016-01/execution-image/vmlinux`.

[All nine preparations/runs](../../archive/experiments/pp-process-versions/argument-data/attempts.csv) include the first
compile's unavailable helper spelling, a fixture whose unused operands were
removed before verification, the corrected operand-live fixture, and the
passing intermediate pair before the final type-reader adjustment. No
refused fixture is counted as exercising publication. The final extracts
reproduce with `argument_report.py` using the five cited raw/image inputs.

Native VMA attachment/rebinding and general task-entry/direct-call routing
remain open, as do larger process-private components, layout migration and
general suspended-stack retirement. Matching metadata does not prove all
native callers' lifetime or functional-correctness obligations.

After evidence commit `962a60ad0` was pushed, all nine owned build trees
were removed: 2,155,782,144 allocated bytes (2055.9MiB), with no
live process references. [Retirement](../../archive/experiments/pp-process-versions/argument-data/build-retirement.csv) retains
the record. Raw images, source/type inputs and failed runs remain; borrowed
builds and concurrent source edits were untouched.
