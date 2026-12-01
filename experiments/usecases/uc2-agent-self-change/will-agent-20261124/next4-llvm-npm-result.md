# Fourth agent cohort on the Linux tools build (VERIFY set)

Question: does the readahead window-ramp version (`ra-async-grow-double`,
`page_cache_async_ra`) shorten the task time of a real workload, when control
and candidate run in adjacent boots of the same frozen image with the same
services?

Plan, stated before any guest: [next4-llvm-npm-plan.json](next4-llvm-npm-plan.json).
Runner: [run-verify-linux-ra-async.sh](run-verify-linux-ra-async.sh) (first
set), [run-verify-linux-ra-async-r2.sh](run-verify-linux-ra-async-r2.sh)
(rerun). Packages: USECASE's, used unchanged
(`raw/agent-next4-page_cache_async_ra-20261126/package`).

## Workload substitution

The assignment named LLVM (`LLVMCore`, job 2291) and npm (CLI tests, job 2297).
Both sources were on phobos-vt, which is offline, and the only
installed-toolchain data disk on will is
`inputs/workloads/compilation/workload-data.ext4`, whose `/src` holds
`kernel-tools` only (`debugfs -R 'ls -l src'`). The Linux tools build
(`tools/lib/api`, job 2293) is therefore this set's workload. It is the
smallest of the four: 4.7–6.0 s of task time against LLVMCore's 110 s, so a
null result here is weaker evidence than a null result on LLVM would be.

## Run 20261126-verify-linux-ra-async (job 1740): withdrawn as a measurement

**Its build was outside the declared candidate scope.** The candidate was published into
`/sys/fs/cgroup/case4-database` (`pair-*/launch.sh:50`: `--cgroup
/sys/fs/cgroup/case4-database`) while the build controller entered the
sibling `/sys/fs/cgroup/case4-build` (`pair-*/scoped-services.sh:71-77`).
The rule keys on the cgroup inode (`rt_cgroup_rule_program`) and matches
with `cgroup_is_descendant`, so a sibling group is outside the scope. The
build path and the kernel's descendant rule establish this scope mismatch.
In `pair-01-upstream`, `program-counts.jsonl` also lists `page_cache_async_ra`
with `run_cnt: 0`; that counter does not establish non-execution. The version
was linked, JIT'd and admitted, but no actual candidate-entry witness was
captured. Execution by another eligible task is not ruled out.

| cycle | control s | candidate s | delta s | delta % |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 4.699 | 5.592 | +0.892 | +19.0 |
| 1 | 4.892 | 4.923 | +0.032 | +0.6 |
| 2 | 5.282 | (arm failed) | — | — |
| 3 | 1.347 | 5.962 | +4.616 | +342.7 |
| 4 | 2.666 | 2.443 | −0.223 | −8.4 |

Integrity in every completed arm: `build_rc` 0, `elf_rc` 0, `pg_amcheck_rc`
0, four byte phases 0, `linked_entries == restored_entries == 1`,
`publication_error` 0, `restoration_error` 0, `pipeline_bugs` 0, one
verified program, zero trusted/native/refused. Host load1 max per arm
5.49–9.19. Service p99 (nginx / redis.set / postgres) per arm are in
`raw/usecase-applications/20261126-verify-linux-ra-async/windows.csv`.

Two further defects in this run, both named, neither a reason to repeat:

1. **Cycle 2's candidate arm never finished** (guest console inactive 600 s).
   Its own serial log shows nginx and PostgreSQL clients finishing (`client-rc`
   0) and the Redis CSV holding only its header: `redis.client-rc` never
   appeared, so `case4-hold.sh`'s wait loop blocked forever. The build had
   already completed in that arm (`wall_ns` 4,441,771,903, rc 0). Nothing was
   exported, so the arm contributes no number.
2. **Task time shifted by 4.4× inside the run**, from 5.0–6.0 s in cycles 0–2
   to 1.35 / 2.44 / 2.67 s in cycles 3–4, with the same command and the same
   workload. The guests of cycles 3–4 also lived ~91 s against ~600 s for
   cycles 0–2: the first three boots sat in a 590–605 s host window with
   290–297 s of summed vCPU runqueue wait per vCPU, the last two in a 91–93 s
   window with 20 ms. The two host windows are not comparable, and the first
   three boots ran while another workstream's guests shared the host. Recorded as
   observed; the rerun's arms are read only against each other.

## Run 20261126-verify-linux-ra-async-r2 (job 1741)

Same packages, same workload, same five-pair shape, run once under the named
defect above, with the build nested inside the published cgroup
(`case4-database/case4-build`) so the rule covers it.

The single named-defect rerun has ended. Six arms export successfully (three
complete pairs),while the four arms of cycles3–4 stop after600s of console
silence. Both control and candidate labels fail in those cycles. Each emits
build success and nginx/PostgreSQL client status0,but the Redis CSV stays
at its header and no Redis completion/final archive is emitted. The exact
Redis stall cause lacks a socket/process capture; no cause is invented.
Serial-only build observations stay separate from complete arm results.

The generated candidate scripts now publish at case4-database and put the
build in case4-database/case4-build,confirming eb5c14d948's scope correction.
All three complete candidate arms load one verified program,publish and
restore one entry without errors,and pass byte/ELF/build/pg_amcheck checks.
Actual publication receipts identify program5; joining that ID to the
counters gives93,97 and94 observations respectively,with maximum run_cnt0
in each. These are counter observations,not an execution verdict. In1768,
seven T05 hardware-entry hits of the actual changed avg_vruntime program
coexist with615 observations of that same program's run_cnt0
([entry evidence](next5-avg-vruntime/witness-1768/summary.json)). Thus1741's
284 zero observations cannot show non-execution. No actual readahead-version
entry witness was recorded for1741:its execution reach remains unresolved.
The finite retained profiles have no sampled readahead hit,which also does
not prove absence. No candidate effect is established;1768 does not show
that1741's different candidate ran.

| Cycle | Control seconds | Candidate label seconds | Outcome |
|---|---:|---:|---|
|0|3.636573236|3.256105427|complete; actual entry reach unresolved|
|1|3.055633579|2.566099541|complete; actual entry reach unresolved|
|2|3.097191171|2.582737313|complete; actual entry reach unresolved|
|3|missing final arm|missing final arm|both console-idle failures|
|4|missing final arm|missing final arm|both console-idle failures|

The three complete pair labels have median delta-0.489534038s. That is a
descriptive workload observation,not a gain attributed to the proposed
readahead version. The predeclared five-pair integrity/speed rule is not
satisfied. The placement confound documented below independently prevents
causal attribution,and actual candidate-entry reach remains unresolved.
Decision:not_measured/not kept;this is not a non-execution finding and
no further readahead run follows. Queue return0 comes from the shell runner's
closing echo and the pair driver retaining failures; it does not override
the four failed arms. Full windows,pairs,counters,scripts,serials,exports
and receipts are retained in linux-rerun-1741. Image CC/LD/AR0/0/0.
### Named placement confound (coordinator05:55)

The scope fix nests only the candidate build: pair-00-image launch.sh
places it at /sys/fs/cgroup/case4-build,whereas pair-00-upstream
scoped-services.sh places it at /sys/fs/cgroup/case4-database/case4-build,
under the PostgreSQL group. Thus the three complete pair labels also
compare cgroup placement; the deltas-0.380467809/-0.489534038/
-0.514453858s cannot isolate the candidate. Cycles3 and4 each retain
`run guest incomplete` for both arms. No kept gain and no further
readahead run. Future paired arms will explicitly use the same build
cgroup path in control and candidate. USECASE1742/1743 use the build
parent and are a separate cohort; they are not changed by this record.

### Reach interpretation after1768 (coordinator07:22)

Reach claims use actual entry witnesses tied to the loaded program/address
and observed task. Registered run_cnt values remain raw observations;
zero is not an absence proof. A missing entry observation is reported as
unresolved,not as an unexecuted version. Generated scope paths and the
kernel binding protocol support a separate scope-eligibility argument.
The1768 observation is finite;it does not establish every call,new-branch
coverage or other-scope exclusion.1741's numbers,raw evidence,placement
confound and closed readahead decision are unchanged.
