# Eight-caller text savings did not establish a mixed-input cycle gain

**Question:** At the same eight-step width with eight distinct callers,
what hardware-cycle cost does sharing add versus inline code in KVM?
This follows the [untimed text control](../loop-eight-step-sharing/analysis.md).

**Setup:** Two placements of eight global noinline bound-127 recurrences:
eight inline updates per loop iteration, or one common global noinline
eight-step helper. Both use an unsigned i32 countdown and inline 4/2/1
remainders. Each recurrence has distinct seed XOR/result constants, and
every `x = x * 1664525 + 1013904223` update writes a volatile field.
Sharing is explicit prototype C, with no product compiler pass.

Clang/LLVM 18.1.3, O2, native x86/BPF v3. One-vCPU/4-GiB KVM on unchanged
canonical stock Linux 7.1.8 #10 (Oct 6 build), ordinary BTF scalar signatures,
stock verifier/JIT and unchanged limits. Each BPF entry loads separately
with its reachable functions and its own `.data` map; only the measured
entry attaches to raw getpid. Native entries run separately in guest user
space on matching inputs. Public program information exports actual loaded
function names, translated slots and all JIT bytes; linked native and actual
JIT disassembly are retained.

Each batch processes 256 volatile records with four seeds and selectors
visiting sixteen consecutive records per caller. Count tables are zero,
15 (`small`), 112 (`groups`) and `i & 127` (`mixed`), with mean steps/input
0/15/112/63.5. Each table has 101 trials rotating four BPF/native variants,
with four warmups per variant. Hardware CPU cycles cover the guest task's
user/kernel execution; TSC ticks are recorded separately. Subtract an
unattached getpid or empty native-call baseline in each trial and divide
by 256. Each same-kind pair uses one common baseline. An independent
single-step oracle checks each timed batch's sum, final field and unchanged
inputs. The batch size is the previously admitted source setup.

**Result:** Both stock loads returned `rc=0`; saved `errno=22` on success
has no failure meaning. All **1,616 timed batches** matched (808 BPF / 808
native). JIT text is **3,778 inline / 2,741 shared bytes**, saving 1,037
(27.4%). Entry text is 234 in both; each recurrence is 443 / 289, with one
195-byte shared helper. Slots are 636 / 480; functions nine / ten. Counts
exclude allocation padding and metadata.

Median adjusted hardware cycles/input:

| Table | BPF inline | BPF shared | Native inline | Native shared |
|---|---:|---:|---:|---:|
| Zero | 31.438 | 31.359 | 19.035 | 16.414 |
| Small | 48.637 | 53.371 | 39.277 | 39.145 |
| Groups | 412.902 | 416.980 | 413.641 | 406.270 |
| Mixed | 222.168 | 226.543 | 217.949 | 217.910 |

Paired shared-minus-inline hardware cycles/input (median; middle half;
positive pairs out of 101):

| Table | BPF | Native |
|---|---|---|
| Zero | −0.059; −1.910 to +2.152; 49 | −2.527; −4.613 to +0.164; 27 |
| Small | +4.844; +3.043 to +7.473; 87 | +0.102; −1.523 to +2.914; 52 |
| Groups | +3.820; −0.258 to +6.316; 75 | −2.742; −121.191 to +0.438; 29 |
| Mixed | +4.430; −2.953 to +7.652; 71 | −0.293; −4.082 to +4.363; 50 |

Small-count BPF pairs show a penalty; other middle halves include zero.
No consistent mixed-input benefit, native gain or universal call price is
established. Shared source helper calls/batch are 0/256/3,584/1,920 across
the four tables, versus zero inline; these are source accounting, not measured
call events. Both forms do the same source updates.

All **20 negative adjusted-cycle values**, four negative adjusted TSC values
and all outliers remain; negative corrections are not negative work. The
common baseline cancels in same-kind placement pairs, while separate windows
still permit noise. BPF-minus-native pairs use different baselines. No
filtering or perf scaling; no timed variant reported multiplexing.
Clocksource was unobserved (`/sys` unmounted). A manual post-run snapshot
observed 17 other QEMU processes, without measuring timed-window contention.
Scheduling/frequency, layout, register allocation and entry/counter glue
remain confounders; no host-idle or affinity control was imposed.

Native inline recurrences are leaf bodies; shared recurrences preserve
callee-save registers and make direct loop calls. Native entries use jump
tables; BPF entries use branches. JIT retains 15 static field stores per
inline recurrence, seven per shared recurrence and eight in the helper.
All 19 ELF functions emit zero BPF stack sizes; machine
frames remain. Processed instructions are 39,602 / 36,941 (limit 1,000,000),
total states 2,410 / 2,413, peak 232 and maximum states/instruction 37 in both.

**What it teaches:** Text savings and cycles need separate measurement.
Source reuse reduced loaded text while the mixed-input timing remained
inconclusive; small BPF inputs paid a measured paired penalty. Common
baselines make the placement comparison independent of their subtraction,
without removing execution-window noise. No Linux-function speed, WK gain
or product policy follows. Aggregate checks do not prove every input,
dynamic store, fault or concurrent observation.
[Lesson](../../../../../archive/lessons/px2-eight-caller-sharing-cycles.md).

**Data/raw:** [results.csv](results.csv) (16 rows), [paired.csv](paired.csv)
(16), [samples.csv](samples.csv) (1,616), [admission.csv](admission.csv)
(two), [functions.csv](functions.csv) (19), [host-context.csv](host-context.csv)
(one); together **293,165 bytes**.
[Raw](../../../../../results/proto-loop-eight-step-sharing-cycles-20261010): about
3.7 MiB compressed sources/commands, IR, objects, loader, complete KVM
serial/archive, stock logs, native/JIT code, timings and post-run diagnostic.
Initial and final extraction sources are retained. Uncompressed build files
remain until this analysis and extracts are pushed; compressed evidence
remains thereafter. Canonical inputs stay in place. One small KVM run;
no whole-image batch or product edits.

```sh
python3 experiments/proto/archive/loops/loop-eight-step-sharing-cycles/run.py --out results/proto-loop-eight-step-sharing-cycles-NEW --iterations 256
python3 experiments/proto/archive/loops/loop-eight-step-sharing-cycles/extract.py --out results/proto-loop-eight-step-sharing-cycles-NEW --csv-dir experiments/proto/archive/loops/loop-eight-step-sharing-cycles
```

**Next:** Does interleaving callers rather than visiting sixteen consecutive
records per caller change the sharing cost on the same count distributions?
