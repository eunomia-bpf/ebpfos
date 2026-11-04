# Signal-layout and unmount entry costs

Two more witnessed functions have matched body comparisons: **eight KVM boots,
288 passing workload windows and 1,344 retained samples**, with no observer
recursion losses. Native Linux boots separately. Both repeat orders activate
and restore the original compiled functions. Both forms use CLOCK_MONOTONIC /
bpf_ktime_get_ns, with the TSC clocksource checked before and after each boot.
[Run counts](scale-summary.csv), [repeat costs](scale-function-repeats.csv).

| Function | Repeat 0, native→compiled | Repeat 1, native→compiled |
|---|---:|---:|
| siginfo_layout | 40→30 ns | 30→30 ns |
| umount_check | 100→120 ns | 70→70 ns |

These sampled spans include tracing and exclude the entry binding jump. Rounded
equality and a reversing difference do not establish zero overhead or a fixed
charge per check. The signal helper has nine common classes per repeat: three
job/input contexts in each of three windows. Actual scalar pairs are SIGUSR1 /
SI_USER and SIGRTMIN / SI_QUEUE; the BusyBox and signal jobs remain separate
classes. No named-entry SIGCHLD class is claimed. Every matched result set agrees.
[Actual scalar inputs and returns](signal-inputs.csv),
[all matched classes](scale-matched-classes-00.csv).

The unmount object and authority table are unchanged from the file-core study.
Its first formal is unused in both original and prepared IR; the second is a
memory address. The generic dual-IR observation reader therefore ignores the
first word and compares the second's NULL state. Numerical addresses retain all
bits. This repairs an observation mismatch without changing code, authority or
verifier facts. Pointer contents, cache state and allocation history are still
unmatched. The signal helper's two scalar arguments retain their native 32-bit
widths. [Roles](argument-roles.csv),
[reader controls and same-object comparison](../input-argument-roles/analysis.md).

The signal root grows **54→88 instructions / 156→263 bytes**. Its two generated
arithmetic helpers add 55 instructions / 222 bytes: the full compiled graph is
**143 instructions / 485 bytes**, excluding the loader. The helpers implement
the constant-table computation; the sampled code values 0 and -1 take the
nonpositive-code path before those calls. Their static size is not executed
work for these inputs. The unmount root grows **5→15 instructions / 19→46 bytes**,
with two IR NULL guards and one checked-read call. Its generated read helper
adds 20 instructions / 65 bytes, making **35 instructions / 111 bytes** overall.
Neither graph has native boundary calls or saved loop state. These counts
describe generated checks and code, not a measured nanosecond charge for each.
[Every root copy](scale-code-counts.csv), [generated bodies](generated-bodies.csv).

All 24 signal windows check 2,304 records: 768 user signals, 768 queued signals
and 768 child exits, including sender, code, payload and exit status. The child
checks exercise the workload without demonstrating a call to this particular
named helper. Ordinary BusyBox, file, pipe and process checks also pass, as do
1,536 group sorts, 768 ramfs cycles and 768 palette readbacks.
The observed compiled arms record 480 signal-layout and 192 unmount entries.
[Checks and actual entries by boot](workload-checks.csv).

Probe-free compiled/native whole-command ratios are 0.836→1.003 for BusyBox,
0.478→1.126 for files, 1.051→1.066 for pipes, 0.771→1.102 for processes,
1.162→1.072 for signals and 0.947→1.014 for the witness command. Large differences
and reversals, also visible in unrelated commands, prevent attributing a whole
command speedup to these short bodies. These runs replace two functions; they
do not price a complete compiled OS. [All windows](scale-workloads.csv),
[ordinary ratios](scale-workload-ratios.csv), [probe disturbance](scale-observer-cost.csv).

The source refresh selects, compiles, admits and prepares the original signal
helper in one admission KVM, using the existing compiler and scalar return ABI.
Its earlier enum-return refusal remains in the old profile. A separate four-boot
pilot passes 48 windows before the main comparison; neither pilot nor admission
is included in main totals. [Source outcomes](source-outcomes.csv),
[pilot](../input-argument-roles/pilot-summary.csv).

Current coverage is **216/279 body comparisons, 220 sampled and 226 active**;
218 have any matched span, including two suspended-only wall spans. Sixty-three
body prices remain missing: 53 inactive, six active but unobserved, and four
without common nonsuspended inputs (two of those have suspended wall spans).
The main studies total **180 KVM boots / 3,804 passing windows**. The original
266-name tables remain frozen. RQ2 remains incomplete.
[Current coverage](../../../../../experiments/eval/overhead/scale-current-coverage.csv), [remaining outcomes](../../../../../experiments/eval/overhead/scale-current-stops.csv).

Raw: `results/u-overhead-signal-layout-20261019/{source,pilot,primary}/` retains
source admission, commands, consumed inputs, KVM output, clock checks, entries,
JIT exports and samples. `derived-inputs.zip` retains only the two functions'
source/prepared IR, objects and authority tables. `comparison-inputs.zip` freezes
readers, decoded code and report inputs. The frozen compiler source and binary
are retained in `results/u-overhead-reg-not-init-20261019/compiler-source.tar.gz`;
the observation reader's source, binary and controls are also retained under
`results/u-overhead-input-roles-20261019/`. No canonical whole IR, BTF or image was
copied and no whole-image batch ran. LLVM18.1.3/BPF and inherited L1 Linux7.1.8
retain the existing verifier checks and unchanged 2,048-subprogram /
one-million-instruction limits. [Readback](readback.csv) replays report tables,
code counts and aggregate joins. New compiler/verifier rules: **0**. Source
annotations added: **0**. WK acceptance of preceding compiler changes remains
pending.
