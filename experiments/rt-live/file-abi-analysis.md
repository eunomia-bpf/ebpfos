# Configured file entries through the shared framework

Raw: `results/rt-file-abi-20261018-01/`.

The retained file/pipe cut's largest entry class is a real image layout
mismatch: its incoming `struct file` metadata is168 bytes, while the execution
image's object is160. The existing complete-object entry check correctly
refuses it. Recompile the same19 selected functions from13 configured,
unmodified Linux C units through `python3 tools/rt.py source`. All19 selected
source files match the current kernel checkout. This is a source-recompilation
comparison, not a rule applied to identical optimized IR; no entry check,
verifier rule/budget, registration or KOperation changes.

The shared pipeline compiles17, admits9 complete objects and offers all9.
Six entries emit, load and link together: `vfs_setpos`, `generic_file_open`,
`generic_file_rw_checks`, `file_seek_cur_needs_f_lock`, `pipe_lock` and
`pipe_unlock`. Each scoped pair runs6→0→6→0, with30 matching entry-word checks.
The first workload has424 checks/window; the extended copy workload has536.
Across two separate-native/compiled pairs, all5,760 checks match. A further
scoped admission guest makes5 KVM starts total. Native loads no target objects.
[Functions and every stop](../../archive/experiments/rt-live/file-abi-data/functions.csv), [source files](../../archive/experiments/rt-live/file-abi-data/sources.csv),
[workload checks](../../archive/experiments/rt-live/file-abi-data/checks.csv), [shared receipts](../../archive/experiments/rt-live/file-abi-data/live/functions.csv).

The first workload observes only the two pipe helpers. Native disassembly shows
an ordinary direct call from `vfs_copy_file_range` to `generic_file_rw_checks`.
Adding user `copy_file_range` operations checks copied bytes, explicit offsets,
shared descriptor cursors and a read-only-output refusal. In the final pair,
`generic_file_rw_checks` executes32 calls, and the two pipe helpers48 each,
128 total. The other three linked entries have zero observed calls; existing
inline caller code is not credited as execution of their replacement. These
are whole-workload differentials, not isolated per-function equivalence.
No timing study runs; all per-call costs remain unmeasured.
[Calls](../../archive/experiments/rt-live/file-abi-data/live/call-counts.csv), [cost scope](../../archive/experiments/rt-live/file-abi-data/cost.csv).

The source recipe also exposes10 earlier stops rather than preserving all19
old admissions: six unresolved native imports, two trusted/null verifier
refusals, and two type-stage compiler stops. The nine successful admissions
retain three entry refusals: `get_pipe_info` has an unsupported pointer result;
`inode_set_ctime_to_ts` and `simple_inode_init_ts` use formals omitted by the
native ABI. No failed admission or prepared-only candidate receives link credit.
Older successfully linked cohorts remain separately scoped; this experiment
withdraws no previous record.

Four names are new to the checked evidence union. The exact reference and
result are in [headline.csv](../../archive/experiments/rt-live/file-abi-data/headline.csv); the union combines
separate checked cohorts and is not simultaneous whole-image activation.
The existing WK collector discovers the shared named receipts automatically.
The same public compile/verify/prepare/link pipeline, resident commands and
native differential transport are used throughout; no new runner is added.

The image is the same separately booted L1-capable Linux7.1.8#6 used by the
preceding file arrivals, bzImage SHA256
`3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b`.
Clang/LLVM18.1.3 tools are captured. Runtime guests use4 CPUs/2GiB; the scoped
admission guest uses the shared source pipeline's4GiB setting. Existing
instruction/subprogram limits stay unchanged. File state, layouts and locking
stay in place; the existing independent entry journals do not prove a
module-wide atomic switch or arbitrary in-flight retirement. Joint effect
rollback, different compatible per-process algorithms and PoCs5/6 remain
unaccepted. Their closed timebox is not reopened. The coordinator's next
priority supersedes further six-entry runs: process the entire admitted but
unlinked gap in large framework batches and classify every refusal.


After `0efcd68b5` pushed the evidence, retirement removes the one old build
and two expanded raw trees:2,850 files/131,907,584 summed allocated path bytes
(not measured net freed space). Both archives retain unchanged hashes and
reproduce all evidence tables;all5 KVM serial streams remain readable. Only
the new whole-gap build remains. [Retirement](../../archive/experiments/rt-live/file-abi-data/retirement.csv).
