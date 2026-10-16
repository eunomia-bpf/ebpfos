# Balanced guarded-memory batches and native controls

The experiment reuses the existing full-source ordinary memory proposal,
original `is_mergeable_anon_vma` and the agent revision that defers selected
populated merges. It compares three arms: separate native Linux, two compiled
copies of the original body, and compiled original/revised bodies. No new
source-policy edit is introduced. Each arm has default locked and explicit
public-unlock configurations and two ordinary boots with reversed arm order.
Four separate counted boots cover both compiled comparisons/configurations.

Each guest retains one 256-byte libsodium allocation and process through a
1,048,576-update stream, 32 trials, native restoration and free. A deterministic
xorshift32 generator chooses ABBA or BAAB per four-trial block; eight blocks
guarantee 16 observations per requested slot and eight adjacent pairs in each
order. Seeds are 13/29 for the two ordinary repeats and 13 for counted controls.
The native arm uses those slot labels for the same native implementation.
The identical arm switches two separately loaded copies of the same original
ELF. The policy arm's slot 2 is the existing revised body.

Every selection is followed by one excluded warm-up batch and one measured
batch. Both remain in the extract. A batch performs 16,384 protection/data
updates plus 16 fork/COW snapshots inside timing. It includes library calls,
shadow updates and COW work; it excludes publication, warm-up, reporting, initial
allocation and final free. It is not a kernel-function or bare syscall timer.
Warm-up permits the original policy to normalize the prior policy's layout
before a measured batch, but does not prove complete state equivalence.

Adjacent-pair ratios are slot-2/slot-1 time, regardless of execution order.
Block ratios are the geometric mean of their two pair ratios. Guest summaries
use the geometric mean of 16 adjacent-pair ratios. Batches and blocks share
one process, allocation and boot; they are not independent guest replicates.
Only two ordinary boots per configuration/comparison are supplied. Shared-host
and loaded-copy variation remain; no confidence interval or universal speedup
is inferred. Unchanged-body/native controls assess the same order labels without
the policy edit. Counted timing is kept separate, with no observer subtraction.

All arms also run BusyBox, CPU-accounting, round-robin and pipe/syscall commands
in two fixed rounds. All 128 jobs pass. Across configurations, copies and
comparisons, ordinary compiled/native command ratios span BusyBox 0.816–1.035x,
accounting 0.648–1.065x, round-robin 0.306–1.813x and pipe 0.625–1.172x.
These command times remain separate from paired batches; their variation is
not an isolated compiler cost or policy benefit.
[All jobs](balanced-workloads.csv), [ratios](balanced-job-ratios.csv).
No new per-call nanoseconds are measured; the earlier
[complete-source memory spans](current-state-analysis.md) retain their scope.

Raw: `results/ev-eval-20261016-29/`. Real KVM uses four vCPUs/2 GiB and the
retained Linux 7.1.8 #6 image
`results/rt-export-symbol-20261016-01/execution-image/bzImage`, SHA256
`44ee138af79de0913260cba55b81eeabef9fd217b5b9eb14e459f16c5e1c8540`.
Actual TSC readbacks before/after do not prove cross-CPU synchronization.
The same original/revised complete-source BPFv3 objects, manager, C worker,
unmodified libsodium 1.0.18, libc and loader are retained EV22 artifacts.
The worker was built with GCC 13.3.0; the stripped library's compiler is unknown.
Original/revised root JIT bytes are 508/720, processed instructions 220/279.
The identical comparison uses 508/220 in both slots.

The evaluation C++ controller uses Clang 18.1.3, frozen EV19 RT implementation/
headers and retained authority objects/static libbpf. Only evaluation control
adds optional balanced sequencing, retaining both batches and two active
faulty-body admissions before continuing work. Exact new C++ dependencies,
argv, warnings and sources are in `built-source.tar.gz`; retained input binaries
and their historical source archives remain available. No host package install,
kernel, product-runtime, verifier/JIT, authority or budget change, new native
registration or whole-image batch. The inherited 2,048-subprogram cap (upstream
256), million-instruction limit, retained graphs and partial native Linux scope
remain. [Runner](../balanced_run.py), [reader](../balanced_report.py).
