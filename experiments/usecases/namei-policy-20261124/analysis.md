# Path lookup as an eBPFOS policy component (todo item 23, system-call bullet)

Question: can a namei_ext path-view policy, which needed new hooks in a
modified kernel, be written instead as a new eBPFOS version of the
unmodified path-lookup function itself, produced by the existing component
producer, checked by item 19, and published to one scope?

Frozen inputs: kernel c6426300d8, the restored Native and images on will,
the existing producer and item 19 checker. Nothing was rebuilt except one
component version through the producer.

## 1. Policy chosen from namei_ext

namei_ext (commits 4918f88536..623fcce634) added a `cgroup/namei_ext` hook
to lookup and readdir. Its policies return PASS, HIDE, REDIRECT or
SELECT_TARGET. `select_portal` and the `ws` branch of
`agent_workspace_view` need registered lower objects (target ids) supplied
through the hook context; the unmodified kernel has no such registry. The
HIDE branch of `agent_workspace_view.bpf.c` needs none: a lookup of the
whiteout name `deleted.txt` in the agent's cgroup returns ENOENT, while other
cgroups see the file. This is W2 Agent Workspaces, namei_ext's headline
workload (AgentFS/BranchFS/YoloFS whiteouts).

Where it lives in fs/namei.c of v7.1.8: every name component of a path walk
goes through `walk_component` (inlined into `link_path_walk`), and the last
component of openat through `open_last_lookups` -> `lookup_fast_for_open`
(inlined into `path_openat`). Both call `lookup_fast` (line 1838) first, for
cached and uncached names, in RCU and ref walk, before `lookup_slow`.
`lookup_fast` is its own component in the image (object-0_13173.o), as are
`__lookup_slow`, `link_path_walk` and `path_openat`. One version of
`lookup_fast` therefore covers stat/open/access/exec and intermediate
directories. Its first statement tests `nd->last` (length 11, then bytes)
and returns ERR_PTR(-ENOENT). `may_lookup` in `link_path_walk` has already
run, and -ENOENT in RCU mode is an existing outcome (negative dentries)
released by `terminate_walk`. The rest of the body is the original.
Outside this one component: readdir listing (namei_ext also hid readdir
entries; that is `iterate_dir`/filldir), `lookup_one_qstr_excl` used by
unlink/mkdir/rename, and O_CREAT|O_EXCL, which skips `lookup_fast`.
Source: `lookup_fast.c`.

## 2. How a single component version is produced and checked here

From USECASE's case 2 (uc2-agent-self-change/will-agent-20261124):
`prepare.py` splices one C definition into the original translation unit
through a clang VFS overlay, compiles it with the unit's own Kbuild recipe,
extracts the function, binds its calls to image koperations and packages it
(`package/files.json`). Item 19 is the standalone report-only checker
`verifier.tools.componentizer.effects.sites`: `inspect` reads the ELF on the
host; `replay` normal-loads original and candidate in a guest (verify-only,
log level 15, 6 GiB, 4 vCPU); `review` compares candidate sites with the
original's. Scoped execution uses `uc1-specialized/application_cases.py
--switch-package P --switch-application build --scope-from-start`: the
package is published to the build cgroup while nginx, Redis and PostgreSQL
run in their own cgroups with the original, and it is withdrawn during the
run (before/after-withdraw byte checks). Our `prepare.py` is USECASE's
adapter with the repository-root depth and defaults changed to
lookup_fast / fs/namei.c / fs/.namei.o.cmd.

## 3. The version, its producer job and item 19

Producer job 1535 (heavy, trial 1795562737809801901) returned 0 in 13 s:
one component, program `lookup_fast`, tier auto, at
`raw/namei-lookup_fast-hide-20261124/package` beneath the edit-loop-native
tree. No kernel, Native or image was built. Receipt, preparation record,
frontend proposal and codegen log: `producer-1535/`.

The emitted eBPF begins with the policy as written: instruction 3 compares
`nd->last.len` with 11, instructions 5-27 compare the 11 name bytes, and a
match sets -2 (ENOENT) and returns; any other length falls through after
3 loads and one branch. Host item 19 `inspect` (`item19-host/`):

| Object | Bytes | eBPF insns | Writes | Unknown |
|---|---|---|---|---|
| image original lookup_fast (object-0_13173.o) | 680 | 85 | 0 | 2 |
| producer's own compile of the unmodified source | 3,496 | 437 | 48 | 26 |
| hide version | 3,704 | 463 | 48 | 26 |

The policy adds 26 instructions to what the same producer emits for the
unmodified source. The 380-instruction gap to the image original is the
producer's, not the policy's: in the image, `lookup_fast` calls the
`try_to_unlazy` and `try_to_unlazy_next` components; the frontend output
of the changed unit still calls them (`component/source.bc`), but after
single-function extraction the producer's stage passes inline them
(load.bc calls `__legitimize_mnt`, `lockref_get_not_dead`, ...).

Item 19 guest replay job 1537 (kvm, trial 1795563110576287358) returned 0
(`site-review-1537/`): the image original normal-loads `verified`
(105 insns processed) and is accepted by reflexive inheritance. The hide
version is `rejected` by the normal verifier, load_error -22, at instruction
49: `value -103079215104 makes ptr_or_null_ pointer be out of bounds`, in
the inlined `legitimize_links` loop over `nd->stack[nd->depth-1]`
(namei.c:823-826). The name-byte reads at 4-27 were accepted on that path.
The unchanged `review` then reports status rejected: the normal rejection
plus 8 new_shared_write sites (writes to nd->depth, nd->path.dentry/mnt,
nd->flags, nd->seq, nd->next_seq from inlined `drop_links`/
`try_to_unlazy[_next]`, delayed_call.h:28 and namei.c:943), and 232 pending
correspondences. All 8 writes are in inlined callee code; the policy itself
only reads `nd->last`. The version is not admitted to the verified tier.

### Second producer run: callees kept as providers

USECASE's adapter passes only the target to the producer, so the
target's static callees are inlined after extraction. Our `prepare.py`
gained `--providers`: extra functions selected for compilation as
providers while `targets` stays `[lookup_fast]` (the producer's own
documented option, "other compiled members remain providers"). Job 1549
(heavy, trial 1795563836399611771) returned 0 with
`--providers try_to_unlazy,try_to_unlazy_next`, output
`raw/namei-lookup_fast-hide-r2-20261124`. The package still holds one
component, `lookup_fast`; its load.bc calls `try_to_unlazy`,
`try_to_unlazy_next`, `__d_lookup_rcu`, `__d_lookup`, `d_invalidate` and
`dput`, the same callee set as the image original. Host inspect: 936 bytes
(117 insns) against the image original's 680 (85), writes 1 (a stack slot,
instruction 89) against 0, unknown 0 against 2 (`item19-host/
version-providers.json`, `producer-1549/`). The policy costs 32
instructions; on every lookup whose last component length is not 11 it
executes 2 of them (length load and branch). `package-verified/` is the same object with tier
`verified` in image.tsv, for a normal-load arm.

### Item 19 replay 1551: four inputs in one guest

1541 (two-input attribution replay) waited for the launcher's free-memory
condition and was killed by us unstarted; 1551 (kvm, trial
1795563935156064998) replaced it with four inputs and returned 0
(`site-review-1551/`). Normal verifier and unchanged `review`:

| Input | Normal load | Item 19 |
|---|---|---|
| image original | verified, 105 insns processed | accepted (reflexive) |
| producer's compile of unmodified source | rejected -22 at insn 23, same ptr_or_null_ offset_bounds | rejected: normal + 8 new_shared_write, 214 pending |
| hide version, inlined callees (1535) | rejected -22 at insn 49, same message | rejected: normal + 8 new_shared_write, 232 pending |
| hide version, callees as providers (1549) | verified, 166 insns processed | open: 0 failures, 68 pending (50 coverage, 18 site) |

The 1535 rejection is therefore the producer's single-function inlining of
`try_to_unlazy`, present without the policy. With the callees kept as calls
the policy version passes the normal verifier, and item 19 finds no failure.
Its 18 pending sites are original sites whose line coordinates shifted
(the replacement drops the 13-line doc comment and adds the test), plus one
new read: the 1-byte loads through `nd->last.name` at line 1839
("source/BTF/guard correspondence unresolved"). The 50 coverage entries are
unresolved memory bases/guards. Open is the same standing as USECASE's
atime version (1510 verified, site open); it is not item 19 acceptance.

## 4. Guest arm: scoped publication with a real build

Job 1561 (kvm, trial 1795564828136564934), started at 00:00 UTC with
quiet.lock absent and 22 GiB available, runs `measurement-plan.json`'s
verified arm: USECASE's unchanged runner, libbpf build (make -j4 on the
restored Linux tools data disk) in the build cgroup, nginx/Redis/PostgreSQL
in their own cgroups with the original, two pairs, `package-verified`
published from start with `--load-verified-tiers`. Output:
`raw/usecase-applications/20261124-namei-lookup-fast-hide-verified`.

Observed (serial and worker logs, windows.csv: `measurement-1561/`):

| Arm | Loader | Build wall | Build/ELF/validation rc | nginx req/s | pgbench tps |
|---|---|---|---|---|---|
| pair-00 image (original everywhere) | none | 99.73 s | 0/0/0 | 2,655.66 | 48.40 |
| pair-00 package (hide version in build cgroup) | `loaded lookup_fast verified`, 544-byte JIT, verified 1 / trusted 0 / refused 0, linked 1 | 70.19 s | 0/0/0 | 2,722.19 | 70.22 |

In the guest the version passed the kernel verifier at publication and the
libbpf build completed correctly under it. These are not timing results:
will's load average was 25-35 on 16 CPUs from other workstreams' guests during
the run; USECASE's 1527 image arm on the same workload took 28.54 s with
nginx 16,224 req/s and pgbench 809.6 tps. The image arm then returned 1:
"guest console inactive for 600s" after its build, with redis.csv holding
only its header, the same incomplete-guest failure USECASE recorded for
1516/1518. The package arm ended the same way at 00:30 (returncode 1,
"run guest incomplete"; console silent after 00:20, past its build and
before the withdrawal phase). Both arms stalled in the Redis client under
the same host load, the original arm without any package, so the stall is
not attributed to the version. pair-01 had just booted; at 00:31 we killed
1561 (pueue kill, then the exact leftover runner/guest pids 1047934,
1158252, 1159121, 1159122, 1159138 of this job) to return will's CPUs to
the other workstreams, since a run under this load yields no valid timing.
Result: the version was published verified to the build cgroup and a real
build completed under it; no task-time ratio, service-tail ratio or
withdrawal observation exists.

## 5. Comparison with namei_ext's own numbers

namei_ext measured its hook, not a replaced function (docs/evaluation.md at
623fcce634): FxMark MRPL with the hook compiled in but unattached was
1.0009/1.0083/1.0007 of stock at 1/2/4 workers (60 boots); an attached PASS
program kept 0.901-0.934 of unattached throughput, SELECT/PASS 0.981-0.999.
W2 Agent Workspaces lifecycle p50 was 5.51 us against FUSE's 62.64 us
(11.32x [11.24, 11.64], 20 boots), and a build-cache compile ran 2.18x
faster than FUSE. Its HIDE action ran through a cgroup-attached program
called from the new hook on every lookup and readdir.

The eBPFOS version needs no hook and no kernel change. Outside its scope the
image's original `lookup_fast` runs, so there is no unattached cost to
measure. Inside the scope the per-lookup addition is the 2-instruction
length test (the full 27-instruction name test only for 11-byte names),
against namei_ext's program dispatch per event. The scope is the
publication's cgroup, where namei_ext used `cgroup/namei_ext` attachment.
What namei_ext had and this version lacks: readdir hiding, the policy
map/counters, target selection (REDIRECT/SELECT need registered lower
objects), and a policy changeable without producing a new component.
No task-time comparison exists yet (section 4).

## What remains

- Item 19 for the provider version is open (68 pending, 0 failures);
  acceptance needs the shifted-coordinate site correspondences and the new
  `nd->last.name` byte-read site resolved by the checker's owners. No
  checker or verifier rule was changed here.
- A valid task-time comparison: rerun `measurement-plan.json`'s verified
  arm (or job 1561's remaining pair) when will is not oversubscribed; the
  1527 run shows the same runner completes in about 4 minutes per pair.
- A hidden-file observation in the guest: the build runner never named
  deleted.txt. The probe is now in the runner (`application_cases.py`, the
  snapshot template): nginx's start writes `/tmp/nginx/html/deleted.txt`, and
  at `midrun` a child moves itself into `case4-build` and then into
  `case4-database` and runs `stat -c '%s %n'` on that path, writing
  `whiteout-<cgroup>.stdout`/`.stderr` and `whiteout.rc`. The in-scope probe
  needs a run whose guest was built from this commit (job 1719); until one
  lands, the observation is instrumented, not measured.
- Rollback while running: the runner withdraws the package mid-run
  (before/after-withdraw byte checks); no arm reached that phase here.
- readdir hiding (`iterate_dir`/filldir) and the `lookup_one_qstr_excl`
  path for unlink/mkdir/rename, as further versions in the same scope.

## The measurement in the database cgroup (USECASE, 2026-11-25)

The earlier arms were all stillborn: they published with
`--switch-application build`, which places the loader in
`/sys/fs/cgroup/case4-build` - the cgroup the build controller occupies - and
with `--scope-from-start` the loader's own child releases `clients-go` only
after publication, so the controller and the loader wait on each other and the
guest never leaves `before-publication`. The same failure shape was found
independently in W2 (case study 2). These runs change that one argument to
`database`; packages, pairs, image and every other setting are unchanged
(`measurement-plan-dbslot.json`, jobs 1702/1703).

### `lookup_fast` as a trusted-tier version - one complete pair

| | image (control) | candidate (`lookup_fast`) |
|---|---|---|
| publication | - | `linked 1` |
| guest reached `CASE_REALTIME_END` | yes | yes |
| pgbench transactions | 5940 | 5821 |
| pgbench failures | 0 | 0 |
| Redis GET rps | 3281.42 | 3433.79 |
| Redis GET p99 ms | 24.463 | 24.847 |
| Redis SET rps | 2901.15 | 2852.22 |
| Redis SET p99 ms | 39.839 | 37.759 |

So the policy component publishes at run time over `lookup_fast` - its one
entry, `auto` tier - the three services keep serving (`failed 0`), and the
version is withdrawn before the run ends. The differences between the arms are
inside the run-to-run spread of this workload, which is the expected size for
a component that only changes one function's first test.

### `verified` tier vs `auto` tier: the packages differ, the stall does not

The two packages differ in exactly one thing - the `tier` column of
`image.tsv`, `auto` in `package/` and `verified` in `package-verified/`; the
files are otherwise identical.

All eight guests of the two cohorts (jobs 1702 verified, 1703 trusted) split
by one observable, not by the package:

| run | guests | reached `publication-return` | reached `CASE_REALTIME_END` |
|---|---|---|---|
| verified pair-00/01 image + upstream | 4 | 0 | 0 |
| trusted pair-00 image + upstream | 2 | 2 | 2 |
| trusted pair-01 upstream | 1 | 1 | 1 |
| trusted pair-01 image | 1 | 0 | 0 |

Every guest that passed `COMPONENT_PHASE publication-return` finished; every
guest that stopped at `COMPONENT_PHASE before-publication` sat for the full
600 s console allowance and never reached the end marker. The trusted
cohort's own image control (no package at all) is one of the four stalled
guests, so the stall is not caused by either package and not by the tier
column.

What the runs establish, and nothing more:

- the `auto` package's complete pair is a real measurement (table above);
- the `verified` package did not produce a pair in this run, because all four
  of its guests stalled at the same phase - recorded as what the runs show;
- the stalling phase is before publication returns, so the confined number
  is the publication step itself, not the function the entry replaces.

`1702` was killed after its first pair to free a KVM slot; its pair-00
directories are kept at `/var/tmp/pair-00-image`.

## The whiteout probe: instrumented, then repaired (job 1719, 2026-11-25)

Question: with `lookup_fast` published, does a lookup of a name that the
lower layer hides (a whiteout) return ENOENT from inside the same scope, while
the name is visible to a process outside it? The probe is written for this:
nginx's start writes `/tmp/nginx/html/deleted.txt`, and the `midrun` snapshot
stats it from a child that moves itself into `case4-build` and then
`case4-database`, recording `whiteout.rc`, `whiteout-<cgroup>.stdout` and
`.stderr`.

Job 1719 (`20261125-namei-whiteout-probe`, 1 pair, `--switch-application
database`, `--scope-from-start`, package `raw/namei-lookup_fast-hide-r2-20261124/package`):

| arm | last phase | `CASE_REALTIME_END` | `whiteout.*` |
|---|---|---|---|
| pair-00-image (no package) | `before-publication` | no (600 s) | none |
| pair-00-upstream (package) | `publication-return 0` | yes | none |

The candidate guest published and finished (`publication.rc 0`, 4697.3 nginx
requests, 176.35 pgbench transactions, Redis GET 3761.18 rps; 1 trusted
entry linked and restored), so this is the first run in which the probe could
have fired - and it produced no `whiteout.*`. Cause, from the
built guest scripts:

- `case4-snapshot.sh` did contain the probe (`grep -c "Whiteout
  observation"` = 1), and `nginx-midrun.sh` did create `deleted.txt`, so the
  probe source reached the guest;
- but the `midrun` snapshot was never taken. `launch.sh` calls the snapshots
  `clients-started`, `before-publication`, `after-withdraw` and
  `clients-finished`; `case4-hold.sh` calls `published` and
  `before-withdraw`; nothing calls `midrun`.

`midrun` is injected only on the `--switch-global` path. This arm publishes
with `--cgroup /sys/fs/cgroup/case4-database` (`--scope-from-start`, package,
no build of its own), which puts the live window inside `case4-hold.sh` run as
image-link's child (`hold_inside_loader`), and that path had no `midrun`
snapshot. Job 1670's earlier finding - that a `midrun` taken before the
release sees no client - does not apply here, because the hold runs after the
release.

Fixed in `application_cases.py`. The first fix was still wrong and job 1723
showed it: the insertion ran *after* the hold files were written (`for name,
text in [...]`), so the guest received the old text, and its control arm's
hold had no `midrun` at all. The line is now installed where the hold is
built, for both hold paths - `--build-data-disk` (`build_disk`) and the
loader-child path (`hold_inside_loader`). Verified by calling
`switch_workload(a, execute=False)` and reading the two generated
`case4-hold.sh` files: candidate and control both now run
`published` -> `midrun` -> the build/client wait -> `before-withdraw`, and
`sh -n` passes on each. Re-run as job 1726 (`20261125-namei-whiteout-probe4`).

Job 1719's own guests are kept as what they show: the package publishes and
the candidate arm completes with full service metrics, the control arm stopped
at `before-publication` (the same stall as the other control arms), so the pair
is not matched; and the probe measured nothing. `run-output.tar.gz` of the
candidate lists 166 exported files and none of them is `midrun` or
`whiteout*`, which confirms the snapshot was never taken rather than taken and
lost.

## The whiteout observation, measured (job 1727, 2026-11-25)

Job 1727 (`20261125-namei-whiteout-probe4`, same arguments as 1719) is the
first run in which the `midrun` snapshot exists in both holds, so the probe
fires. Each guest writes `/tmp/nginx/html/deleted.txt` at nginx start, then at
`midrun` stats it twice from a child that moves itself into a different cgroup
first: once inside `case4-build`, once inside `case4-database` (the cgroup the
package is published to, `--switch-application database`).

| arm | package | `case4-build` | `case4-database` |
|---|---|---|---|
| pair-00-image (control) | none | `25 /tmp/nginx/html/deleted.txt`, rc 0 | `25 /tmp/nginx/html/deleted.txt`, rc 0 |
| pair-00-upstream (candidate) | `namei-lookup_fast-hide-r2` | `25 /tmp/nginx/html/deleted.txt`, rc 0 | `stat: can't stat '/tmp/nginx/html/deleted.txt': No such file or directory`, rc 1 |

What this shows, exactly:

- With the `lookup_fast` version published over `case4-database`, a lookup of
  the same name from inside that scope returns **ENOENT**, while the identical
  lookup from `case4-build` in the same guest at the same instant returns the
  file and its 25 bytes.
- With nothing published, both scopes return the file. So the difference is
  the published version, not the probe or the cgroup the child sits in.
- The two stats run back to back from one child, in a fixed order
  (`case4-build` then `case4-database`), and the name exists for the whole
  window (nginx wrote it at start, the control arm reads it twice).

The arm also completed as a pair: both return codes 0, and the ratio table
(`pairs.csv`) is populated - nginx requests 1.84x, redis SET 2.06x,
redis GET 1.65x, pgbench transactions 2.10x for the candidate over its own
control. Those ratios are from two different boots in one window, so they are
recorded as what the run reported, not as a causal claim; the deciding
observation for the namei case is the scope-local ENOENT above, which is a
bisected result inside a single guest.

Note on cost: this took three submissions because the probe was placed after
the hold files were written (1719: no `midrun` at all; 1723: `midrun` in the
candidate's hold, still absent from the control's). 1727 is the run where the
snapshot is in both holds, and it is the one reported.
