# Remaining functions on the broader native-call image

Twenty already witnessed functions were compiled against the retained WK image
and its actual8,518 registered native calls. Seventeen compile, ten complete
objects admit, and nine real entries prepare. Four have matched body samples
in the main run. This changes the image/native-call catalog, not the compiler
rule being measured; earlier image failures remain published.
[Every source outcome](source-outcomes.csv).

Eight separate native/compiled KVM boots pass288 workload windows and retain
4,240 samples with zero observer recursion losses, unmatched returns,
migrations or read failures. Root costs include probes and exclude the entry
binding jump; input classes match scalar words and pointer NULL state, not
mutable kernel objects or wake-up queue contents.
[Workload checks](workload-checks.csv), [counter totals](scale-counter-totals.csv).

| Function | First repeat, native→compiled ns | Second repeat, native→compiled ns | Root code and calls |
|---|---:|---:|---|
| `complete_with_flags` | 2270→2475 | 985→1020 | 27→37 instructions; one additional NULL guard; same three lock/wake/unlock destinations, with a call/return replacing the native tail jump. |
| `tty_unlock` | 40→40 | 40→45 | 13→19 instructions; one additional NULL guard; native code inlines the fast mutex release, generated code calls `mutex_unlock`. |
| `tty_unlock_slave` | 130→210 | 135→207.5 | 19→15 instructions; native code inlines the unlock work, generated code calls the separately linked `tty_unlock`. No additional explicit NULL-guard site. |
| `tty_write_lock` | 280→100 | 70→90 | 29→33 instructions; one additional NULL guard; generated code calls the full interruptible mutex-lock helper rather than the native inline fast path. |

All32 native/JIT root records are decoded. None of these roots has generated
loop checks or loop-state storage. The peer unlock's smaller root still adds
a component call: `tty_unlock` is also replaced in this profile. Its observed
entry counts are21 native/24 compiled per observed boot, consistent with
three peer unlocks reaching that separate entry. Code size alone therefore
does not predict cost. Completion costs depend on actual queued work, and
the write-lock reversal does not establish a compiler speedup or an isolated
per-check tax. [Repeat prices](scale-function-repeats.csv),
[code counts](scale-code-counts.csv), [actual call edges](scale-code-edges.csv).

The four prepared syscall wrappers have **zero entry calls in both forms**,
despite successful fixtures. The native dispatcher's code calls `ksys_dup3`,
`ksys_unshare`, `do_mseal` and `__vm_munmap` directly; those wrapper bodies
were inlined away at these call sites. Their symbols/BTF records and live
bindings do not establish execution. Each boot checks3,840 timed requests
and192 warmups for each wrapper; these remain native functional controls,
with no compiled-wrapper request price. The input-device stop function also
has zero calls in this workload. [All request/count receipts](uncalled-wrapper-requests.csv).

Probe-free workload ratios are retained by repeat: BusyBox0.966/1.041,
files1.089/1.125, pipes1.135/1.148, processes0.970/1.196 and syscall fixtures
0.996/1.534. These replace nine entries, with four observed; they are not a
completed compiled-OS cost or a causal tax for every source input.
[Workload ratios](scale-workload-ratios.csv).

The existing syscall argument-frame decoder is now shared by both entry
controllers. It reads the first five x86-64 syscall words at their actual
image BTF offsets; it grants no pointer capability. Other functions retain
their ordinary register/NULL classes. Eleven host signature controls retain
scalar records and reject incomplete, narrow, bitfield, unrelated and
multiple-argument frame shapes;14 existing syscall-report controls pass.
A separate two-boot differential on the already priced personality entry
records1,368 real calls in each form,300 retained samples,23 common classes,
zero read failures and matching actual syscall words/results. It uses the
older RT image where that real entry is called. This validates the decoder;
it adds no new function to coverage. The first five words are not a claim of
complete frame or kernel-memory equivalence. [Decoder proof](frame-proof-counter-totals.csv),
[matching prices](frame-proof-function-repeats.csv).

The four-boot pilot passes48 windows/702 samples and is excluded from main
prices. One admission boot checks the selected source cut. Raw:
`results/u-overhead-catalog-refresh-20261019/{source,pilot,primary,frame-proof}/`.
The raw directory retains the native-dispatch disassembly and host controls.
`derived-inputs.zip` retains the selected source/terminal/prepared graphs,
objects and field authorities. Actual binaries, controller sources, sampled
windows, clock checks and entry restoration receipts stay compressed.
`comparison-inputs.zip` freezes the readers and report inputs. The entry
audit is frozen in the preceding shared-memory study; the BPF compiler remains
LLVM18.1.3 and the inherited L1 Linux7.1.8 checks/budgets are unchanged.
No canonical IR, BTF or image is copied; no whole-image batch runs.
Source annotations added: **0**.

Current coverage becomes **223/279 body comparisons,227 sampled/234 active**;
225 have any matched span. Fifty-six body prices remain missing:45 inactive,
seven active/unobserved and four without common non-suspended classes,
including two suspended-only comparisons. Main comparisons and helper/reader
diagnostics total **218 KVM boots/4,888 passing windows**. Pilots and admission
boots remain separate; the original266-name reports remain frozen. RQ2 is
still incomplete. [Current coverage](../../../../../experiments/eval/overhead/scale-current-coverage.csv),
[remaining outcomes](../../../../../experiments/eval/overhead/scale-current-stops.csv).
