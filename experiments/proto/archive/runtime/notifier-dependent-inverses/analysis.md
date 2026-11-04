# Dependent state changes under native notifier compensation

The KVM run `results/px1-notifier-dependent-inverses-20261010a/` executed the
native module in [probe.c](probe.c). It measured a counterexample: native
compensation left shared state altered even though both undo callbacks
succeeded and division was exact. The adjacent [measurements.csv](measurements.csv)
contains all 64 cases, the module result and separately labeled derived totals
(66 records, 14,181 bytes). [extract.py](extract.py) reads the raw console and
checks each recorded callback transition, order, return and final value.

## Small setup

Three callbacks use priorities 30, 20 and 10 to run in slot order 0,1,2,
despite registration order 2,0,1. Slot 0 adds `delta`. Slot 1 either adds
`factor` (commuting control) or multiplies by `factor` (dependent changes).
Slot 2 captures the value and vetoes with `notifier_from_errno(-EIO)` without
changing it. Undo subtracts the corresponding addition or divides by the
factor. Every successful callback returns `NOTIFY_OK` (1).

Each case selects a blocking or raw head (`kind=0/1`), additions or
addition-then-multiplication (`effect=0/1`), native robust compensation or the
reverse-order control (`method=0/1`), initial value 0 or 17, factor 2 or 8,
and quotient 1 or 7. Set `delta=factor*quotient`. The 64 combinations avoid
overflow, underflow and nonintegral division; the largest recorded value is
584. The raw chain's caller mutex protects registration, the complete
forward/undo operation and unregistration. No other task accesses these heads
or this word; no callback sleeps, schedules work or creates an external effect.

Method 0 calls the actual `blocking_notifier_call_chain_robust` or
`raw_notifier_call_chain_robust` API. Method 1 calls the ordinary native
forward chain and then directly invokes these two known successful callbacks
in order 1,0. This control supplies no generic ledger or discovery of inverses.
The blocking forward API releases its read lock before those direct control
calls; static callback storage and absence of other callers make the control
safe here. Its lock scope differs from the native robust API.

The native implementation in
[kernel/kernel/notifier.c](../../../../../kernel/kernel/notifier.c) starts the
compensation traversal at the same head and limits it to `nr-1` callbacks.
In this fixture it visits slots 0 then 1 and excludes the clean veto callback.
The experiment leaves each measured result intact through unregistration and
output; only the next case resets the word. Callback text and storage remain
resident until module removal.

## State and return results

Every case logged five callback events. Native compensation recorded codes
`0,1,2,10,11`; the reverse control recorded `0,1,2,11,10`.
Codes 0–2 are APPLY; codes 10–11 are UNDO. All 64 outer calls returned 32774,
which decodes to -EIO. All 128 undo entries returned 1, and no undo callback
stopped traversal. `undo_rc0/1` are unused zeros for the native method;
`step_rc3/4` carry its actual undo returns. The direct control records returns
in both places. All heads were empty after unregistration; all error counters
were zero. The module reported `cases=64 status=pass` and the guest
reported `PX1_EXIT=0` after successful module removal.

| Changes | Undo method | Cases | Restored | Residual cases |
| --- | --- | ---: | ---: | ---: |
| Two additions | Native forward order | 16 | 16 | 0 |
| Two additions | Explicit reverse order | 16 | 16 | 0 |
| Add then multiply | Native forward order | 16 | 0 | 16 |
| Add then multiply | Explicit reverse order | 16 | 16 | 0 |

For initial value `x`, factor `m` and `delta=m*q`, the dependent forward
operation produces `m*(x+delta)`. Subtracting `delta` before dividing by `m`
produces `x+(m-1)*q`. Dividing first and then subtracting `delta` produces `x`.
The observed native residuals were 1, 7, 7 and 49 across the factor/quotient
choices, for each initial value and head type. Their sum over 16 cases was
256. All 32 actual divisions had remainder zero, including the 16 with a
residual. This rules out truncation as the cause of this counterexample.

Representative blocking traces (`delta=56`, `factor=8`, `quotient=7`):

| CSV index | Initial | Undo order | After add | After multiply / veto | After first undo | Final |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 19 | 0 | Subtract, divide | 56 | 448 | 392 | 49 |
| 27 | 0 | Divide, subtract | 56 | 448 | 56 | 0 |
| 23 | 17 | Subtract, divide | 73 | 584 | 528 | 66 |
| 31 | 17 | Divide, subtract | 73 | 584 | 73 | 17 |

The corresponding raw cases have indices 51, 59, 55 and 63. Overall there
were 192 APPLY entries, including 64 clean vetoes, and 128 UNDO entries.
Forty-eight cases restored the word; 16 retained a residual. A passing fixture
verdict means these recorded outcomes matched the experiment's expectations;
it does not mean every operation restored its initial state.

## Measured intervals and limits

`call_ns=end_ns-begin_ns` covers the instrumented forward call, veto and undo
sequence. Raw mutex acquisition precedes the timer. Unregistration and console
output follow it. Each group contains eight samples, one per parameter
combination, with no baseline subtraction.

| Head | Changes | Method | Samples | Minimum ns | Maximum ns |
| --- | --- | --- | ---: | ---: | ---: |
| Blocking | Two additions | Native | 8 | 350 | 440 |
| Blocking | Two additions | Reverse control | 8 | 360 | 1330 |
| Blocking | Add then multiply | Native | 8 | 340 | 820 |
| Blocking | Add then multiply | Reverse control | 8 | 350 | 1580 |
| Raw | Two additions | Native | 8 | 280 | 360 |
| Raw | Two additions | Reverse control | 8 | 290 | 340 |
| Raw | Add then multiply | Native | 8 | 260 | 380 |
| Raw | Add then multiply | Reverse control | 8 | 260 | 300 |

These small, instrumented intervals establish the setup's scale. They do not
compare equivalent API implementations or establish ordinary-call overhead,
switch latency or product performance. There are no concurrent observers,
pointer aliases, layout migration, actual code retirement, eBPF compilation
or verifier admission in this experiment. Reverse-order success is confined
to these two arithmetic inverses; it proves no general rollback protocol.

## Raw evidence and environment

The first build and first KVM run succeeded. The existing runner
[rcu-function-switch/run.py](../rcu-function-switch/run.py) built only this
small native module with the existing kernel build, then booted its existing
image with `-enable-kvm -cpu host -smp 4 -m 512` and a temporary small
initramfs. No canonical image, IR or BTF was copied and no whole-image batch
ran. The guest identified itself as Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63 SMP PREEMPT_DYNAMIC dated
2026-10-03 23:25:12 UTC. The recorded toolchain was GCC 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18).

The console switched to `kvm-clock` at 0.774814 s and reported a watchdog
read timeout on remote CPU 1 at 1.429752 s, with no later clock-source switch.
There was no WARNING, Oops or kernel BUG. All 64 numeric rows were intact;
extraction required no serial-log repair.

Raw remains untracked and compressed under
`results/px1-notifier-dependent-inverses-20261010a/`: `console.log.gz`,
`build.log.gz`, `commands.json.gz`, `compiler-qemu.txt.gz` and
`summary.txt.gz`, totaling 15,497 bytes. Commands and summary were compressed
losslessly after the run. Temporary module/initramfs files were removed by
the runner. Raw output is retained through publication of this analysis and
its adjacent CSV.

## What it teaches

The native robust notifier API preserves its callback protocol; it does not
derive a transaction inverse for shared state. A compiler must preserve that
Linux behavior. A component runtime that needs all-or-nothing restoration
must reason about dependencies between effects in addition to whether each
inverse exists and returns success. This experiment adds a shared-field
counterexample to the earlier
[independent-field prototype](../notifier-robust-rollback/README.md).
See the [lesson](../../../../../archive/lessons/px1-notifier-dependent-inverses.md).
