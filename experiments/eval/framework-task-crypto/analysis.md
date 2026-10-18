# Task-selected crypto proposal stops at the selection boundary

**No task link, compiled application execution or pricing result.** The shared
measurement completes its native control, then stops on the first counted
preflight: `is_mergeable_anon_vma` loads as a complete object, but task cold
linking returns `-ENOENT` (`missing_native_entry` in the raw reply). The active
set stays empty and no recovery is pending. The shared runner does not launch
pricing or the final oracle after this refusal. [Exact stop](refusals.csv),
[task journal](task-journal.csv), [object load](loads.csv).

Raw: `results/wk-framework-task-crypto-20261018T113312Z/`. Two real KVM starts
retain the native control and refused counted preflight. The original/proposal
and unchanged libsodium client are byte-for-byte reuses of the earlier global
trial; the shared task controller, manager, measurement client and PID observer
are reused from the preceding task trial. No component is recompiled and no
canonical IR, BTF or image is copied. [Inputs](inputs.csv), [preparation](preparation.csv).
The fixed horizon is 5,000 future jobs, chosen before KVM. The supplied known
cost is 11.516540138 seconds: 0.480094670 seconds of current intake plus the
prior measured 11.036445468 seconds of shared runtime/client preparation,
charged again. Historical source/image construction and current boot/transport
remain excluded. No decision is reached, so this cost produces no keep claim.

The complete native control runs 5,260 primary and 5,260 co-running peer jobs:
**43,089,920 real secretbox/open pairs**, 21,040 COW checks, 31,560 expected
access faults, 10,520 authentication refusals and 10,520 freed allocations.
All data and cleanup checks pass. Native work and exported timings are retained
in numbered CSV parts, each at most 1 MB. [Counts](summary.csv),
[every application](crypto-cases-01.csv), [access checks](crypto-access-01.csv),
[cleanup](crypto-cleanup.csv), [complete jobs](measurement-jobs.csv).
These are native-only results; phase labels do not create a compiled comparison.
Explicit sodium_munlock remains a separate security choice, not default-locked
secret storage. Native Linux is the baseline; sched_ext has no hook on this path.

The refusal is a real selection-domain limit, not a missing helper body.
Read-only inspection of the actual borrowed execution ELF finds the native
helper at `0xffffffff81354710` and zero matches among its 472 syscall-table
slots. [Entry scope](task-entry-scope.csv). The image's pinned kernel
`b63b2cdf8c92bcc0b778fb789e5c374cb1f89d22`, `kernel/ebpfos/task_views.c`,
only publishes actual syscall exports and returns ENOENT outside that table;
that source is retained compressed with the run. Existing global linkage of
this internal memory helper does not establish per-process helper replacement.
Routing the real caller closure and preserving shared-state compatibility remain
open. This attempt is closed at the measured refusal; it does not reopen PoC8.

The candidate has one complete-object load. Its concise verifier log names only
the volatile-read helper as safe for its prototype: **zero independently named
root admissions**. [Per-subprogram attribution](per-subprogram.csv) keeps these
claims separate. All-eBPF closure remains unmeasured, with real helper bodies
and checked native imports retained. No placeholder body, verifier change or
budget change is introduced. Both guests use the same retained L1 Linux image,
SHA256 `e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f`,
4 vCPUs, 2,048 MiB and TSC readbacks. The inherited subprogram cap is 2,048,
compared with upstream 256; the instruction budget remains 1,000,000.
[Contexts](contexts.csv), [complete host walls](host-costs.csv).

Whole-image headline change: **0 linked and 0 witnesses**. Application speedup,
binding cost, isolated switch pause and per-process benefit are unmeasured.
The shared CSV writer now partitions large extracts without dropping rows;
small extracts retain their names and bytes. All 21 measurement host tests
pass and all 24 preceding task tables replay byte-identically.
[Verification](verification.csv). The host CSV field-size refusal is retained,
then repaired within the existing 1 MB extract bound. These packaging checks
add no execution credit. Derived inputs and raw remain until this analysis and
bounded extracts are pushed; the retirement plan removes this build and the
older global framework raw only after pushed readback.

[Compressed archive](archive-summary.csv) retains 47,443 derived-input, source and raw members with full CRC readback. [Independent replay](independent-readback.csv) reproduces all 14 primary tables with zero compiler/KVM calls. [Retirement plan](retirement-plan.csv) and the older-raw readback preserve this build and older global raw until their analyses and extracts are pushed.

After pushed analysis and CSV readback, [retirement](retirement.csv) removes 45,277,184 allocated regular-file bytes of this owned build and older framework-evolution raw. All primary tables replay after deletion. Latest two full scoped payloads are framework-task-evolution and framework-task-crypto; older payloads remain ZIP-only. Canonical inputs and the active census remain untouched.
