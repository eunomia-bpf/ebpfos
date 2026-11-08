# Preserve complete exec inputs across migration, 2026-10-14

The original Linux `bprm_stack_limits` component now retains incoming scalar
work through entry closure, pending-call deferral, container migration,
cancellation and publication rollback. Separate native and eBPF KVM guests
agree on the complete histories. Each accepts eight requests, defers each
before source execution, then executes, completes and acknowledges each once
in the newly published version. Six of those source calls return `-E2BIG`;
an error return consumes the request just as a successful return does.

The component remains the closure-complete original selected in
[the first exec component measurement](binprm-component-analysis.md), with
the owned-container migration measured in
[the preceding layout step](binprm-layout-analysis.md). No Linux source body
or source ABI changed in this step. The measured entry registrations are
private runtime registrations; this does not replace Linux's live exec route.

## Product change

The previous arrival record carries two 64-bit scalar arguments. Exec-limit
work needs `p`, `rlim_stack.rlim_cur`, `argc` and `envc`: two 64-bit scalars
and two signed 32-bit counts. A new generic compiled C
[`arrival_triplet`](../../runtime/link/compiled/arrival_triplet.h) record adds one
64-bit argument after the existing record. Its size is 56 bytes; the existing
48-byte record and its interfaces remain unchanged. The third word retains
both counts' original signed representations. The operation number remains
the nonzero FIFO request number, separate from the acceptance generation.
Zero counts therefore have no special meaning for operation identity.

`ebpfos_arrival_accept_triplet` reads all three argument words, claims the
existing inventory writer, accepts the base record, stores the third word
only on success, then releases the writer. Refused acceptance leaves every
record byte unchanged. Existing registered-entry selection, deferral and
completion operate on the base record and retain the third word. These are
scalar values, without pointer authority or a suspended executing continuation.
The runtime C is compiled through the project's pipeline and admitted as
eBPF; C++ drives the test and uses libbpf's C API, and Python reports results.

The fixture accepts request 16, 32, through 128 while the old entry set is
closed and a source call is held. It then reserves the input against the old
registration without executing it. That pending holder prevents migration.
Explicit deferral returns the input to waiting and clears the old holder.
Every full input record is checked through pointer refusal, copy, cancellation,
resumed old-source progress, another copy, partial publication rollback,
successful publication and old-version removal. After publication the same
acceptance selects the new code and registration generation, executes the
original source, and completes once. An executing input cannot defer.
Duplicate acceptance (including a changed third word), stale acceptance,
stale completion, duplicate completion and repeated dispatch refuse without
mutating the current input or execution slot.

The existing BTF-generated migration still changes the outer owned container
from 408 to 416 bytes, preserving the complete 408-byte inner `linux_binprm`
and checking the new prefix's reverse default. The private inventory contains
one object. All its declared private users close and publish together. A valid
source-created filename pointer into the owned buffer still refuses before
any migration store; clearing it permits retry. Non-null rebasing and external
aliases are outside this measured inventory.

## Runs and retained evidence

All raw output is compressed under these six new roots:

| Raw root under `results/` | What ran | Outcome |
|---|---|---|
| `rt-binprm-arrivals-20261014-01/` | Initial primary host preparation | Missing static libbpf archive; no KVM |
| `rt-binprm-arrivals-regression-20261014-01/` | Initial layout regression preparation | Same missing archive; no KVM |
| `rt-binprm-arrivals-wheel-regression-20261014-01/` | Initial wheel regression preparation | Same missing archive; no KVM |
| `rt-binprm-arrivals-20261014-02/` | Complete-input migration, separate native/eBPF guests | Both control and BusyBox workload return 0 |
| `rt-binprm-arrivals-regression-20261014-02/` | Preceding exec-container test, separate native/eBPF guests | Both return 0; complete preceding histories retained |
| `rt-binprm-arrivals-wheel-regression-20261014-02/` | Preceding wheel prepared-abort test, separate native/eBPF guests | Both return 0; complete preceding histories retained |

The regression baselines are `results/rt-binprm-layout-20261014-05/` and
`results/rt-wheel-prepared-abort-20261013-01/`. Each successful root retains
source snapshots, commands, selected source/native IR, actual contracts,
generated migration, verifier logs, guest output and `work.tar.gz`. Failed
roots retain their traceback and source snapshots; `work-archive-verified.json.gz`
records byte verification before any expanded private work is retired after
this analysis and its CSVs are pushed. Canonical IR, BTF and images are read
in place.

The three failed preparations reference the retired
`.build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a`.
The runner now defaults to the library in the selected image's build tree.
Its actual resolved path is
`/var/tmp/sc-native-inline-cr4-20261012/image/tools/bpf/resolve_btfids/libbpf/libbpf.a`,
SHA-256 `7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
The current context records that path and hash. This is a new library input,
not a claim to recover the retired archive. Both regression pairs retain
identical component/runtime executable sections and complete histories.
The recurrence is recorded in the existing
[shared-input lifetime lesson](../../lessons/canonical-inputs-tmp.md).

All six guests use four CPUs and 1 GiB, Linux 7.1.8 `#6 SMP PREEMPT`, built
with Clang/LLD 18.1.3. The existing L1 image SHA-256 is
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Compiler artifacts are restored from
`results/rt-vm-registered-direct-20261013-02/`; their actual identities and
passes are in [context CSV](binprm-arrivals-context.csv) and raw context.
No kernel change, new native entry, KOperation, verifier rule or budget
change was needed. No whole-image compilation or admission batch was run.

After execution, one empty trailing line was removed from
`binprm_layout_control.h`. Rebuilding the complete static C++ controller with
the 20 retained native objects and the same library produces the identical
binary, SHA-256
`8a1649e8adef18929bee1fb25739d4614b3a12cb39f4df8c652cd82706ba5797`.
Primary raw `header-eof-correction.{json,log,h}.gz` records this host check;
the original executed header is also retained. This is a byte-identical
rebuild, not another guest run.

## Differential result

[`extract_binprm_arrivals.py`](extract_binprm_arrivals.py) checks complete
unprojected native/eBPF histories, independently computes the original limit
arithmetic and every complete inner record, and checks the arrival record's
56 bytes, including its third word and padding. It verifies all 128 FIFO
iterations execute once, acceptance and claim generations remain distinct,
both registration cells publish together, cancellation resumes old source,
retry copies its latest state, and failed publication restores old routes.
Pointer-address observations compare complete before/after objects separately
within each guest. Actual per-guest pointer values remain raw.

| Primary measurement, per guest | Result |
|---|---:|
| Original Linux source calls | 160 |
| Successful / error returns | 97 / 63 |
| Accepted / deferred / executed / completed / acknowledged inputs | 8 / 8 / 8 / 8 / 8 |
| Accepted inputs returning success / `-E2BIG` | 2 / 6 |
| Held executing calls | 8 |
| Loads / closes / publications | 9 / 9 / 9 |
| Cancellation cycles / partial-publication rollbacks | 8 / 8 |
| Lifecycle refusals / stale inverse refusals / pointer refusals | 245 / 9 / 8 |
| Reported failures | 0 |

The 63 errors comprise 28 negative-count, 21 pointer-space and 14 low-stack
pointer cases. The accepted counts explicitly include `(0,0)`,
`(-1,INT_MIN)` and `(INT_MAX,INT_MAX)`. Error returns retain the previous
`argmin`; completion does not replay them. Primary histories contain 223
arrival observations, 119 owner/migration states, 476 ledger rows and 320
source entry/return rows. Source calls use both entry slots: 64 in slot 0
and 96 in slot 1.

The report passes 56 comparisons. It verifies the primary's four unchanged
source-provider/component executable sections and exact selected source/native
IR against the preceding layout run. Both regression pairs preserve all five
preceding component/runtime executable sections. The earlier wheel pair also
preserves generated copies and BTF contracts. The BusyBox producer is unchanged.
The primary manager's verifier reports 14,679 processed instructions; source
components retain 1,602/1,599, 163/164 instruction slots and four function
records. Every captured admission limit remains 1,000,000. These verifier
counts describe this image and these programs, not upstream-kernel coverage.

Nineteen `binprm-arrivals-*.csv` files retain the extracted evidence, each
at most 818,682 bytes. Principal tables are
[differential comparisons](binprm-arrivals-differential.csv),
[arrivals](binprm-arrivals-arrivals.csv), [source cases](binprm-arrivals-cases.csv),
[results](binprm-arrivals-results.csv), [effects](binprm-arrivals-effects.csv),
[migrations](binprm-arrivals-migrations.csv), [programs](binprm-arrivals-programs.csv),
[verifier](binprm-arrivals-verifier.csv), [timings](binprm-arrivals-timings.csv),
[trace](binprm-arrivals-trace.csv) and [failed preparations](binprm-arrivals-attempts.csv).
The remaining tables retain contracts, migration plan, ownership, held calls,
source entries, pointer preservation, coverage and context. Primary raw
`extract-command.json.gz`, `extract.log.gz` and `extract_binprm_arrivals.py.gz`
retain the report command, output and code.

## Timing and scope

| Median, microseconds | Separate native guest | Separate eBPF guest |
|---|---:|---:|
| Publication | 2.100 | 8.655 |
| Successful copy | 1.865 | 8.410 |
| Closed interval through publication | 966.907 | 1,283.112 |
| Ordinary fixture call | 1.280 | 2.445 |

Preparation medians are 98.476 ms native and 68.750 ms eBPF; retirement is
91.651/88.002 microseconds. These include fixture clocks, scheduling and
`BPF_PROG_TEST_RUN` transport. The closed interval includes deliberate faults,
observations and retries. They are not isolated source-call costs or a speed
ranking. The unchanged original source has no switching lookup or counter;
entry-boundary runtime accounting and transport still cost work.

BusyBox's native-kernel trace observes 1,245/1,521 `bprm_stack_limits` calls
in the primary guests. FIFO work supplies deterministic scalar requests for
the private original-source entries; it does not intercept those Linux exec
calls or preserve their real argument vectors. RT still privately exercises
five BusyBox-path originals, with zero live replacements. This step adds no
WK admission credit: the retained stage baseline is 60/1,012 admitted,
target 810 and gap 750. Live caller routing, full exec/reference closure,
source registrations, non-null rebasing, executing continuations, runtime
bootstrap/self-replacement and physical reclamation remain open. This finite
test establishes the recorded histories, not general liveness or preservation.

```sh
python3 archive/experiments/rt-component-runtime/run_time.py --binprm --arrivals --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-arrivals-new
python3 archive/experiments/rt-component-runtime/run_time.py --binprm --layout --wheel-unit results/rt-binprm-component-20261013-01/source-input.bc.gz --out results/rt-binprm-arrivals-regression-new
python3 archive/experiments/rt-component-runtime/run_time.py --wheel --prepared-abort --wheel-unit results/rt-wheel-component-20261013-04/source-input.bc.gz --out results/rt-binprm-arrivals-wheel-regression-new
python3 archive/experiments/rt-component-runtime/extract_binprm_arrivals.py --run results/rt-binprm-arrivals-20261014-02 --regression results/rt-binprm-arrivals-regression-20261014-02 --wheel-regression results/rt-binprm-arrivals-wheel-regression-20261014-02 --attempts results/rt-binprm-arrivals-20261014-01 results/rt-binprm-arrivals-regression-20261014-01 results/rt-binprm-arrivals-wheel-regression-20261014-01
```
