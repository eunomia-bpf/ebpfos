# A three-word scalar record at its real entry

The original tnum_step function adds one matched body comparison: **eight KVM
boots, 264 passing workload windows and 1,536 retained samples**, with zero
observer recursion losses or argument-read failures. Native Linux boots
separately; both repeat orders activate and restore the compiled entry. Both
forms use the same monotonic clock and checked TSC clocksource.
[Run counts](scale-summary.csv), [actual entries and decisions](admission-workload.csv).

The repeats retain 45 / 46 common input classes, containing 366 / 359 native
and 352 / 348 compiled samples. Both class-median comparisons round to
**30→30 ns**. Every matched result set agrees. An independent mathematical set
search also agrees with all **1,792 retained native/compiled calls** across
the pilot and main run; it uses the complete value, mask and lower-bound words,
without copying the C function's bit-scan/carry algorithm. This is a bounded
differential, not a proof for unobserved calls. Samples outside common classes
remain retained and unpriced. [Repeats](scale-function-repeats.csv),
[all classes](scale-matched-classes-00.csv), [sampled differential](sampled-differential.csv).

Native code has **25 instructions / 74 bytes**, compiled code **108 instructions /
382 bytes**. Most added static code is the highest-set-bit computation: native
uses three instructions including BSR, while the compiled sequence uses 70
instructions with twelve conditional branches. The rest includes register saves
and stack traffic. There are no inserted memory guards, native boundary calls,
loop checks, saved loop state or generated helper bodies. This attributes code
growth to scalar code generation; the rounded call medians cannot price each
instruction or show zero ordinary overhead. The two source early-return paths
also mean static size is not an executed instruction count.
[Eight decoded root copies](scale-code-counts.csv), [bit-scan region](bit-scan-code.csv).

All 24 admission windows submit the same **9,984 programs**, with **5,376 accepts /
4,608 refusals** across bounds and released-pointer controls. Those submitted
programs are never executed or attached. The real verifier supplies all measured
function calls; no synthetic entry call is added. The observed compiled arms
record 45,504 entries, and the native arms record the same count. BusyBox, file,
pipe, process and other workload checks also pass.
[Requests, entries and restored bindings](admission-workload.csv),
[all ordinary and observed windows](scale-workloads.csv).

Probe-free compiled/native ratios are 0.850→0.971 for BusyBox, 0.643→0.908 for
files, 1.011→1.029 for pipes, 0.711→1.001 for process creation and 0.918→1.046
for admission. Variation and the admission reversal prevent a causal whole-job
speedup claim from these unresolved short spans. Call spans include tracing and
exclude the entry binding jump. Only this function is replaced, so these are
not complete compiled-OS costs. [Ordinary ratios](scale-workload-ratios.csv),
[probe disturbance](scale-observer-cost.csv).

The older image's EPROTOTYPE binding refusal remains historical. A fresh
configured original C compilation admits and prepares the function on the newer
measurement image through the already existing scalar-record ABI; no new
compiler, kernel or verifier rule is needed. The observation reader now retains
all three physical argument words for the two C formals. Five host controls and
a separate four-boot / 44-window pilot validate that correction; the old reader
fails its two-word-record control. Neither admission nor pilot enters main totals.
[Source outcome](source-outcomes.csv),
[observation repair and pilot](../register-word-observation/analysis.md).

A read-only BTF audit checks all 216 previously priced names plus this control
on both measurement images. Only tnum_step has an aggregate parameter wider
than one word, so no earlier body price is invalidated by this correction.
[Older image](older-record-audit.csv), [newer image](current-record-audit.csv).
The existing timestamp-normalization and scheduler-eligibility samples still
have zero common scalar classes even after disregarding their first address
word. Those diagnostic rows come from the previous supplement; no new guest is
claimed and actual timestamp/virtual-runtime bits are retained.
[Unmatched clock words](unmatched-clock-words.csv).

Current coverage is **217/279 body comparisons, 221 sampled and 227 active**;
219 have any matched span, including two suspended-only wall spans. Sixty-two
body prices remain missing: 52 inactive, six active without completed samples
and four lacking nonsuspended common inputs. Main comparisons/diagnostics now
total **188 KVM boots / 4,068 passing windows**. Scope unions span separate
images and replacement sets. The original 266-name tables remain frozen;
RQ2 is still incomplete. [Current coverage](../../../../../experiments/eval/overhead/scale-current-coverage.csv),
[remaining outcomes](../../../../../experiments/eval/overhead/scale-current-stops.csv).

Raw: `results/u-overhead-tnum-20261019/{source,pilot,primary}/` retains commands,
source compilation/admission, consumed inputs, clock checks, entries, exports,
JIT bytes and samples. `derived-inputs.zip` retains only this function's source,
terminal/prepared IR, object and authority, plus the record-audit reader/selection.
`signature-controls.zip` retains the observation controls. `comparison-inputs.zip`
freezes extraction/oracle readers, decoded code, source tables and aggregate
inputs. The borrowed frozen compiler source/binary remain in
`results/u-overhead-reg-not-init-20261019/compiler-source.tar.gz`. The initial
read-only old-object/new-image ABI check is retained in
`results/u-overhead-entry-gaps-20261019/tnum-emitted-contract.json.gz` and receives
no execution credit. [Readback](readback.csv) replays timing, decoded code,
differentials and joins. Existing LLVM18.1.3/BPF and L1 Linux7.1.8 retain their
actual verifier checks and 2,048-subprogram / one-million-instruction limits.
No canonical whole IR, BTF or image was copied and no whole-image batch ran.
Source annotations added: **0**. WK acceptance of preceding generic compiler
changes remains pending.
