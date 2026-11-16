# The agent's own build workload: a real project, compiled in the guest, under its variants

Question (case study 2 of the CORE prompt): take a real coding agent's work — a
`make` over a real project — and run it inside one AOT guest, with the agent's
own replacement bodies of methods that build path executes published for the
agent's cgroup. Does the build still produce a correct program, and what does it
cost?

This is the workload half of the case study. It is not the end-to-end agent: the
proposal here is the checked-in variant for each component (the same packages
`pair-four-refresh-20261116` publishes), not a variant a live model wrote during
the run.

## Setup

| | |
|---|---|
| image | `inputs/aot.bzImage` (job 1125, kernel `8630c440b1`, 08:28 UTC) |
| guest | 8 GiB, 4 vCPUs, `-cpu host`, TSC clocksource, cgroup2 mounted |
| project | redis 7.2.5, the tarball's own directory name; nothing in the harness names the version |
| compiler | the host's gcc-13 closure, staged into the guest: `gcc-13`, `cc1`, `collect2`, `lto-wrapper`, `lto1`, `liblto_plugin.so`, `as`, `ld`, `ar`, `ranlib`, `nm`, `strip`, `objcopy`, `make`, `pkg-config`, `sh`, `dash`, each with its ldd closure; gcc's own include directory and `/usr/include` without C++/boost |
| build | `make MALLOC=libc CC=gcc-13 -j2 redis-server`, then the same for `redis-cli`, over a source tree unpacked afresh in the phase |
| peer | the same build, in a sibling cgroup, for the whole run |
| run | `agent-build-20261116`, job 1197, 294 s wall |

Staging is `stage.py`; the in-guest task and its observable are `buildctl.c`;
the guest harness is `run.py`. Every path in the closure comes from
`gcc-13 -print-prog-name=`, `-print-file-name=` or `ldd`, so a different
toolchain version needs no edit here.

## Phases

Nine: `plain` with the image's own bodies, then per component
`published-<f>` with the agent's body live for the agent's own cgroup and
`rolledback-<f>` after the loader's link is detached. The controller's build
runs as a member of the agent cgroup, so a publication for that cgroup serves
it.

A phase is one build, not a relink: it unpacks `source.tar.gz` afresh into its
own directory, then runs both makes. One make target per invocation, because
redis's top `Makefile` re-enters `src` through `.DEFAULT` for each target and
two targets in one `-j2` make race into `src`'s clean rule.

## The observable

The built program's behaviour, not its bytes: a build of one tree does not
produce byte-identical objects across runs here, so the check runs the program
the phase built.

- start `<built>/src/redis-server` on a unix socket (`--port 0`, `/tmp/<phase>/r.sock`),
  `LC_ALL=C` (the guest ships no locale files and the server exits when
  `setlocale(LC_COLLATE, "")` fails — which is `C` anyway);
- wait for the socket, not a sleep;
- `redis-cli -s <sock> set k v-<phase>`, then `get k` must return `v-<phase>`,
  then `dbsize` must be `1`;
- kill by the pid file.

Deterministic because nothing else answers on that socket and the value is the
phase's own name.

## Results

| phase | component | build ns | built | observed |
|---|---|---:|---:|---:|
| plain | image | 32,152,811,124 | 0 | 0 |
| published-alloc_pid | `function:alloc_pid` | 32,124,625,973 | 0 | 0 |
| rolledback-alloc_pid | `function:alloc_pid` | 31,835,996,354 | 0 | 0 |
| published-filemap_get_entry | `function:filemap_get_entry` | 31,720,481,334 | 0 | 0 |
| rolledback-filemap_get_entry | `function:filemap_get_entry` | 31,278,793,599 | 0 | 0 |
| published-inet_hash_connect | `function:inet_hash_connect` | 31,544,646,038 | 0 | 0 |
| rolledback-inet_hash_connect | `function:inet_hash_connect` | 31,265,636,234 | 0 | 0 |
| published-loop_add | `function:loop_add` | 31,817,769,726 | 0 | 0 |
| rolledback-loop_add | `function:loop_add` | 31,262,556,977 | 0 | 0 |

`built` and `observed` are exit codes: 0 means the build linked both programs
and the built server answered the round trip. **All nine phases: both 0.**

The peer's nine builds ran 31.28–32.08 s over the same period, so the measured
phase's spread (31.26–32.15 s, ±1.4 %) is the spread of a busy 4-vCPU guest
under a second concurrent `-j2` make, not an effect of a publication.

Publication, from each component's own loader log and transaction receipt, all
four `linked 1` / `restored 1`:

| component | tier | `loaded_programs` | publish | detach |
|---|---|---:|---:|---:|
| `alloc_pid` | trusted | 0 / 1 | — | — |
| `filemap_get_entry` | trusted | 0 / 1 | — | — |
| `inet_hash_connect` | **verified** | 1 / 0 | 10.99 ms | 27.6 µs |
| `loop_add` | trusted | 0 / 1 | — | — |

The tier split is the same one verified / three trusted the composition claim
carries (see `component-composition/analysis.md`, "The four-family pair re-run
on the 1125 image"), measured here in a different workload: a build, not a
syscall probe. `program_id_lookup` is 0 for every published program after the
loader released it, i.e. the id was gone on the first query, in all four.

## What this establishes, and what it does not

Established, from this run's files:

- a real project's build runs **inside** one AOT guest from a compiler closure
  staged by the harness, and produces working programs there (the observable is
  the built server answering a round trip through the built client);
- the agent's variant is **live** while that build runs: `hold_ready=yes`,
  `linked 1` before the build, `restored 1` after it, per component;
- the build and its observable are unaffected by any of the four publications;
- the same one-verified/three-trusted tier split appears in this workload.

Not established:

- **no live agent process**: the published body is the checked-in variant, so
  this measures composition under a real build, not a model's edit loop;
- **the timing is not a quiet-machine comparison**: the peer builds
  concurrently for the whole run, so a phase difference of 1 % is not
  attributable to a publication. The nine phase times are a spread, not a
  ranking;
- **the workload is one project on one image**; a heavier or differently
  shaped build (C++ , a big link) is untested.

## Running it

```
python3 experiments/usecases/agent-self-change/build-workload/stage.py \
  --tree /workspaces/store/trees/edit-loop-native --project redis
python3 experiments/usecases/agent-self-change/build-workload/run.py \
  --tree /workspaces/store/trees/edit-loop-native --run agent-build-20261116 \
  --memory 8192 --seconds 3000
```

As a queued job:
`python3 -m tools.jobs submit --kvm --lane CORE --memory-gib 16 -- env RUNG=04-isolation sh -c 'cd /workspaces/repository && python3 experiments/usecases/agent-self-change/build-workload/run.py --tree /workspaces/store/trees/edit-loop-native --run <name> --seconds 3000'`.

Output: `<tree>/raw/components/<run>/tasks.csv` (one row per phase),
`summary.json`, and the launcher's own per-member export under
`<tree>/raw/components/<run>/<run>/` (`tasks.tsv.gz`, `links.tsv.gz`,
`link-*.published.log.gz`, `tx-*.json.gz`, `build-*.log.gz`,
`server-*.log.gz`, `peer.tsv.gz`).