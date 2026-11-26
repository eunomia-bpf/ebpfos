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

**It measured the same kernel twice.** The candidate was published into
`/sys/fs/cgroup/case4-database` (`pair-*/launch.sh:50`: `--cgroup
/sys/fs/cgroup/case4-database`) while the build controller entered the
sibling `/sys/fs/cgroup/case4-build` (`pair-*/scoped-services.sh:71-77`).
The rule keys on the cgroup inode (`rt_cgroup_rule_program`) and matches
with `cgroup_is_descendant`, so a sibling group is outside the scope. The
arm's own program counters say so: in `pair-01-upstream`,
`program-counts.jsonl` lists `page_cache_async_ra` with `run_cnt: 0` — the
version was linked, JIT'd and admitted to the verified tier, and never ran.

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
   three boots ran while another lane's guests shared the host. Recorded as
   observed; the rerun's arms are read only against each other.

## Run 20261126-verify-linux-ra-async-r2 (job 1741)

Same packages, same workload, same five-pair shape, run once under the named
defect above, with the build nested inside the published cgroup
(`case4-database/case4-build`) so the rule covers it.

_Pending job 1741._