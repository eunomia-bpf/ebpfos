# Everything that runs on 04-isolation: the exact commands, in order, with dry-run results

Written for the coordinator's 08:50 item 1 and extended at 09:51 item 4: every consumer of the one isolation
image, so all of them can be queued right behind the build.

CORE, 2026-11-20 (coordinator 08:50 item 1; extended 09:51 item 4). Every command below consumes the one
isolation image and nothing else, so all of them queue behind the build. Substitutions:
`T=/workspaces/store/trees/edit-loop-native`, `REPO=<the repository commit the build ran at>`,
`KERNEL=<the kernel cut the image was built from>`, `TOOLS=<the tools commit at submission>`.

**Dry-run status, all measured today, none writes the tree:**
- `make -n -f experiments/perf/attribution/perf.mk RUNG=04-isolation JOBS=24 PERF_RUN=drycheck <target>` returned
  **rc 0** for each of `perf-workload-tools`, `perf-realtime-pairs`, `perf-case-switch-run`,
  `perf-dynamic-profile`, `perf-dynamic-compare`, `perf-image-symbols`, `perf-case-switch-observer`.
- `verified-census` with an explicit `CENSUS_DIR`: **rc 0** (22 s).
- the build's own `config boot`: **rc 0**, 29 recipe lines (22 s) -- and the real one ran as job 1794.

---

## 0. The build (CORE) -- ran, failed, then succeeded on the 21:47 image

```
python3 -m tools.jobs submit --kvm --lane CORE --memory-gib 40 --cwd /workspaces/repository \
  env RUNG=04-isolation REV=$REPO JOBS=24 \
  sh /workspaces/repository/experiments/edit-loop/pipeline_run.sh $T $T/raw/steps-20261120-isolation-cut-2 \
     config boot
```
Job **1794** at `REV=5b5f4c86c8` / kernel `c6426300d8`: `config` rc 0 / 11 s, **`boot` rc 2 / 452 s**, because the
guest rejected the image's own vmlinux BTF (duplicate `init_uts_ns` VAR in `.data`; see
`CORE/cont.md` 17:05/17:12/17:40Z and `coordination.md` 17:20/17:42Z). **No isolation image exists yet**, so
everything below is queued work, not runnable work, until that boot succeeds.

---

## 1. The measurement row (CONFIGS' ownership; CORE submits nothing here)

```sh
# census: chains on the build id. RETAINED_ONLY is true, so units are not lowered again;
# this runs tools.aot.build + tools.aot.census_export with real KVM guests.
python3 -m tools.jobs submit --kvm --lane CONFIGS --memory-gib 24 --cwd /workspaces/repository \
  --after <build job id> env RUNG=04-isolation JOBS=12 \
  make -f tools/aot/tree.mk T=$T RUNG=04-isolation JOBS=12 verified-census \
       CENSUS_DIR=$T/raw/verified-census-04-isolation-<stamp>

# live: chains on the census. CENSUS= alone sets verdicts and the manifest fallback
# (tools/aot/tree.py:358-362); RAW_FOLDER is optional (tree.py:332-341).
python3 -m tools.jobs submit --kvm --lane CONFIGS --memory-gib 40 --cwd /workspaces/repository \
  --after <census job id> env RUNG=04-isolation JOBS=16 \
  make -f tools/aot/tree.mk T=$T RUNG=04-isolation JOBS=16 live-in-window \
       CENSUS=$T/raw/verified-census-04-isolation-<stamp>
```

**STATUS 2026-11-21 06:24Z (supersedes the 02:12Z block) -- the image exists, the census ran, the live is failing, and column 5 will be BLANK with a per-row cause.**
The three stages have now run on the current image, so this doc is no longer "queued work":

| stage | job | outcome |
|---|---|---|
| build (`config boot`) | 1794 failed at 17:0x; rebuilt | `config` rc 0, `boot` rc 0 on the 21:47 image |
| census | 1802 (`verified-census-04-isolation-20261120T215758Z`) | **20,980** verified of **31,692**; no lost batch (incomplete 1-157 per batch) |
| live | 1803, in flight | **every aot piece fails `-22`**; the runtime arm succeeds 265 of 265 |

**Why the live fails, so no consumer wastes a run on it:** the AOT image's BTF carries 12 duplicate VARs
(`init_uts_ns`, ids 69066/69067, offset 1095360) while `native.vmlinux` has 0, because `tools.aot.build --link-only`
skips the pahole storage-completing wrapper (`build.py:237`: `if not link_only and pahole and native_ir`), so the merge in
`35f60a0548` never runs on the AOT image. Every aot piece loads from that image and dies in
`bpf_object__probe_loading` with `-EINVAL`. **The runtime arm is unaffected**, because it links against the clean Native
base.

**Column 5 will therefore read BLANK** (not 0), with `live_status failed` and `live_path aot`. Corrections measured after the
02:12Z block was written:

- **the cause is a `FileNotFoundError`, not the `-22`.** `replacement_rows` byte-compares
  `read(root/<native_arm>/run/during.txt.gz)` against the arm's (`measure.py:586-591`) *before* it uses the per-definition
  outcomes, and the live spec samples exactly `during.txt` (`outputs=[{'file': 'during.txt'}]`, no `aot_outputs` override).
  Every aot piece lacks that file (the workload loads nothing), while runtime pieces have it at 82 B;
- **the cell is blank, not 0**, because the failure path sets `value=''` for every definition and `summary_rows` returns
  `''` unless some row is non-empty (`measure.py:431-436`);
- **`runtime.csv` publishes `passed`** -- the inner `except` at `measure.py:982` handles the aot arm per-arm and the loop
  continues;
- **the row's own `status` becomes `failed`** (`measure.py:1203` writes the arm's status) and **`native` goes blank**
  (`complete = status in ('passed','verified') ...`, `measure.py:453`), while **`verified` keeps 20,980**;
- **the job exits 1**, not 0: `tree.py:427 return step('live', measure, ...)` and `measure.py:1290` returns 1 unless
  `live_status` is not `failed`. Expect pueue to show the task failed.

Everything from section 2 onward that consumes the *aot live* sees nothing until the AOT image is rebuilt with the merge.
The census (20,980) and column 4 are unaffected: the census loads against the Native base.

The row is then read from `experiments/measure/rungs/04-isolation/runs.csv`, **aot arm**:

| cell | source stage | expected at 31,750 definitions |
|---|---|---|
| definitions / compiled | `compilation.csv`, `aot-boot.csv` | 31,750 / 31,750 |
| running_ebpf_from_boot | `aot-boot.csv` | 31,749 |
| verified | `verification.csv` **and** `aot-boot.csv` (must agree) | ~22,061 |
| live_replaceable | `aot-live.csv` (**not** `runtime.csv`) | new |
| native | `aot-boot.csv` | 1 |

The 2026-11-19-06 attempt's `result.json` reads `live_status failed`, so its 29,145 must not be carried: the fresh
live supplies column 5.

---

## 2. Case study 1 throughput arms (USECASE's prepared commands, `submit_order` 12)

```sh
python3 -m tools.jobs submit --kvm --lane USECASE --after <build job id> \
  env RUNG=04-isolation REV=$TOOLS JOBS=24 \
  MAKEFILES=/workspaces/repository/experiments/perf/attribution/perf.mk \
  PERF_RUN=20261119-final-isolation-exclusive PERF_PIN_VCPUS=1 \
  sh /workspaces/repository/experiments/edit-loop/pipeline_run.sh $T \
     $T/raw/steps-<stamp> perf-image-symbols perf-pairs perf-paired-contention
# the runner is pipeline_run.sh (there is no perf_run.sh). MAKEFILES=perf.mk is NOT read by that
# script: it is GNU make's own environment variable listing extra makefiles, so the recipe of
# tree.mk (which pipeline_run.sh invokes) picks up perf.mk's targets through make itself.
# Verified both ways just now: with MAKEFILES=perf.mk, `make -n -f tools/aot/tree.mk ... perf-workload-tools`
# is rc 0; without it, "No rule to make target 'perf-workload-tools'". So every consumer command above must
# carry MAKEFILES=experiments/perf/attribution/perf.mk or its target does not exist.
```
Targets `perf-image-symbols perf-pairs perf-paired-contention`. Full argv is in
`experiments/perf/attribution/final-isolation-readers-20261119.json` (`submit_order` 12); the template's
`REV=d92532eb09` must be replaced by `$TOOLS`, the tools commit that is current at submission.

## 3. The M10 composition rerun (CORE)

The pair and the 16-phase scoped run are what produced the clause values; on a new image they must be re-read, not
carried. Two steps, both against the booted image's own ELF/BTF (no kernel or image build):

```sh
# the four-component pair, 2 rounds, with the witness
python3 experiments/usecases/component-composition/scoped.py \
  --tree $T --pair $T/raw/components/pair-four-refresh-20261116/pair.json \
  --run four-scoped-<stamp> --rounds 2 --witness

# composed cost against Native, paired (the driver is experiments/perf/attribution/composed_pairs.py,
# NOT a composed.py inside component-composition -- checked: that file does not exist)
python3 experiments/perf/attribution/composed_pairs.py \
  --tree $T --pair $T/raw/components/pair-four-refresh-20261116/pair.json \
  --run composed-native-pair-<stamp> --pairs 4 --hold poll
```
Both are guest runs and belong in a `--kvm` job at 40 GiB; their dry-run form is
`make -n -f tools/aot/tree.mk` on the pair targets, which returned rc 0 for the family used today. The clause table
to refill is the section committed as `11f6d408e7` in `experiments/usecases/component-composition/analysis.md`.

## 4. Case study 2 injections (CORE) -- five variants plus two controls

```sh
for p in memerr scalar frame-overrun uninit-slot logic; do
  python3 experiments/usecases/component-composition/scoped.py \
    --tree $T --pair $T/raw/components/pair-case2-$p-filemap.json \
    --run case2-v-$p-<stamp> --rounds 1 --witness --verified-only
done
```
plus the uninitialised-read variant (`--pair .../pair-case2-uninit-byte*.json`) and the two `alloc_pid`
out-of-bounds variants. **Read this before submitting them:** on the 2026-11-18 image the two `alloc_pid` runs fail
on **both** sides with `-2` (`ENOENT`: "no legacy compiler stack size for alloc_pid; kernel checks BTF frames",
`runtime/link/image_link.c:276`), so they measure a harness load failure, not a verifier verdict. Either fix that
loader input first or expect the same two rows.

## 5. Case study 5 guest runs (KOPS/USECASE's prepared commands, `submit_order` 2-11, 13-24)

21 of the 24 prepared commands are case 3, case 4 and the fork / file-stat / map profiles:

| submit_order | run | targets |
|---:|---|---|
| 1 | `...-workloads` | `perf-workload-tools` |
| 2-4 | `...-case3`, `...-case3-ros2`, `...-case3-attribution` | `perf-realtime-pairs`, `perf-realtime-ros2-pairs`, `perf-realtime-attribute` |
| 5 | `...-observer` | `perf-case-switch-observer` |
| 6-7 | `...-case4-native-preparation`, `...-aot-preparation` | `perf-case-switch-discover/component/operations` |
| 8-11 | `...-case4-{native,aot}-{same-filesystem,mixed-filesystems}` | `perf-case-switch-run` |
| 12 | `...-exclusive` | `perf-image-symbols perf-pairs perf-paired-contention` |
| 13-15 | `...-fork` (native profile, aot profile, compare) | `perf-dynamic-profile`, `perf-dynamic-compare` |
| 16-18 | `...-file-stat` (native, aot, compare) | same |
| 19-24 | `...-map-{0,256,4096}` (native and aot each) | `perf-dynamic-profile` |

Every one takes `RUNG=04-isolation`, `REV=$TOOLS`, `JOBS=24`, `MAKEFILES=.../perf.mk` and `PERF_RUN=...`; each
`--after` names the previous job in its chain, and the first names the build. Their **`REV` must be the tools commit
current at submission**, not the `d92532eb09` frozen in the templates.

---

## 6. Ordering, and why nothing here can run yet

The build must switch the tree to `04-isolation`'s `kernel.config` first (`config` in the build job does that), the
census reads the tree's image, the live reads the census, and every consumer in sections 2-5 boots the image the
build installed. `kvm` is parallel 1, so they serialise regardless.

**Nothing is runnable until job 1794's failure is fixed and the build succeeds.** The failure is a duplicate
`init_uts_ns` VAR in the image's `.data` datasec, produced by pahole from the kernel's `__weak`-then-strong pair
(`init/version.c:49` + the included `version-timestamp.c`); the kernel's own `btf.c` datasec order check rejects it,
so the first BPF load in that kernel fails. A plain Native boot passes because it loads nothing.