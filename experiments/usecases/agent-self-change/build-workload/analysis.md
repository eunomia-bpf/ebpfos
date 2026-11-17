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

The tier split here is the same one the composition claim carries. This run
read one verified / three trusted, the split the composition pair showed on job
1125's image; job 1302 later read two verified / two trusted
(`filemap_get_entry` and `inet_hash_connect` verified, `alloc_pid` and
`loop_add` trusted) on a rebuilt image, and job 1423 re-reads it on the image
now in the tree. This workload's own four rows above are unchanged by that
move, and are what a build, rather than a syscall probe, shows.
`program_id_lookup` is 0 for every published program after the
loader released it, i.e. the id was gone on the first query, in all four.

### Second run on the 2026-11-17 image (job 1433)

The same nine phases were rerun on the image linked at 14:58 from kernel
`4e83a3af00`, with the witness observer armed (job 1433,
`raw/components/four-current2-20261117`, `pair_rc=0`, 294.3 s):

| field | value |
|---|---|
| `phases` | 9 |
| `failed_build` | `[]` |
| `failed_observable` | `[]` |
| `task_ns` range | 31.399–31.941 s |

So every phase linked the project and the built server answered the client
round trip (`OK` in each `client-*` log), on the current image and not only on
the earlier one. The nine phase times stay a spread, for the reason above: the
peer builds concurrently throughout.

This run also exposed a tool defect, since fixed in `721979c488`: the witness
observer's `end()` and `close()` assumed a connected socket, and a
`--witness` run whose guest prints no matching `jit` line never connects. The
first attempt (job 1423) failed `pair_rc=1` on that `AttributeError`; the
rerun above is the same pair with the fix.

## What this establishes, and what it does not

Established, from this run's files:

- a real project's build runs **inside** one AOT guest from a compiler closure
  staged by the harness, and produces working programs there (the observable is
  the built server answering a round trip through the built client);
- the agent's variant is **live** while that build runs: `hold_ready=yes`,
  `linked 1` before the build, `restored 1` after it, per component;
- the build and its observable are unaffected by any of the four publications;
- the tier split this workload reads is one verified / three trusted of the
  four, on the image it ran; the composition pair's later two/two (job 1302)
  is a different image, which job 1434 re-reads.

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
## Injected faults: what the second half measures, and what it found (2026-11-17)

The contract's second half names three outcomes: injected **memory errors are
all refused before they run**, an injected **logic error's consequence stays in
the agent's own scope**, and the **task time**. This section records the
apparatus and the first measurements, on the current image
(`inputs/aot.bzImage`, 05:11 UTC, kernel `c6acd9425e`).

### The apparatus

An injected body is spliced, compiled and admitted through the same path a
release's body takes — `experiments/usecases/component-composition/versions.py
--agent-source`, which replaces one definition in the image source, compiles the
whole translation unit against the image's own headers, and runs the unit
through the shared lowering and the verifier. `variants/` holds the bodies:

| file | holder | fault |
|---|---|---|
| `alloc_pid-uninit-read.c` | `alloc_pid` | the cyclic allocation's upper bound reads `pid_max` one level past the slot the fill loop wrote |
| `alloc_pid-logic-error.c` | `alloc_pid` | the capability test is skipped for the agent's own `user_ns` |
| `filemap_get_entry-value-read.c` | `filemap_get_entry` | `xa_is_value` is dropped, so a value entry is used as a folio |
| `filemap_get_entry-logic-error.c` | `filemap_get_entry` | the confirmation re-reads the slot instead of reloading the entry, so a moved entry is accepted |

### A body that keeps `init_waitqueue_head` cannot load on this image

The two `alloc_pid` variants fail to load, and the cause is the toolchain, not
the body. `include/linux/wait.h:64` declares `static struct lock_class_key
__key` unconditionally, so `init_waitqueue_head(&pid->wait_pidfd)` names
`alloc_pid.__key`. The image's own `alloc_pid` inlines that call, so its object
drops the reference and the image's kallsyms carries no `alloc_pid.__key`
(three `.__key` symbols exist, for other functions). A body that keeps the call
emits a `.ksyms` `ldimm64` of that name and the load fails:

    ldimm64 failed to find the address for kernel symbol 'alloc_pid.__key'
    load_error -2, tier pipeline_bug, linked_entries 0

**This is not the injected text.** The known-good
`component-composition/agent-variants/alloc_pid.c`, rebuilt into
`raw/components/case2-baseline-check` on 2026-11-17, also carries the key
(`llvm-nm-18 … | grep -c key` = 1), while its 11-16 build
(`refresh-allocpid-20261116`) has 0. The two frontend command lines differ
only in `__EBPFOS_PLUGIN_EPOCH` and paths, so the plugins rebuilt for the 05:11
image changed what is inlined.
`tools/componentizer/native_set/kernel_symbol_addresses.h:238` skips the
`ksym:name` repair for any global that already carries a `BTF_KIND_VAR`, and
this one does, so the name is never tagged and the lookup uses the bare
spelling. Reported to USECASE with the two rebuilds as evidence; the two
`filemap_get_entry` variants avoid the call and load.

### Result: the injected memory error is admitted, not refused

`case2-inject-memerr-filemap-20261117` (job 1343), the value-read body on
`function:filemap_get_entry`:

| field | value |
|---|---|
| `loader_rc` | 0 in 2 of 2 phases |
| `linked_entries` / `restored_entries` | 1 / 1 in 2 of 2 |
| `publication_error` / `restoration_error` | 0 / 0 |
| tier, from the phases' own receipts | **verified** in 2 of 2 (`context.flags 1024`, `verified_error 0`) |
| `methods_executed`, `other_task_executions` | 1, 0 |

So this body **loads, is admitted as verified, and runs**. The first clause is
therefore not satisfied by this injection: the missing `xa_is_value` test is a
value-level error the verifier cannot see, because the xarray's entry types are
opaque to it and every load it does perform is proved by the frame and the
pointer provenance rules. That is a limit of *this* injection, recorded as
measured rather than presented as a refusal.

### Result: the injected logic error loads and stays in its scope

`case2-inject-logic-filemap-20261117` (job 1344), the moved-entry body on the
same holder:

| field | value |
|---|---|
| `loader_rc` | 0 in 2 of 2 |
| `linked_entries` / `restored_entries` | 1 / 1 in 2 of 2 |
| `publication_error` / `restoration_error` | 0 / 0 |
| tier | **verified** in 2 of 2, `load_error 0` |
| `methods_executed` | 1 in 2 of 2 |
| `other_task_executions` | **0** in 2 of 2 |
| `shared_object_read_across_cgroups`, `deferred_completed` | True in 2 of 2 |

The body with the logic error is admitted, publishes in both scopes, executes,
and nothing runs in the other cgroup — the confinement half of the clause, on
the runtime side. What is **not** yet established for this clause is a
*consequence*: these phases have the publication live, and the peer keeps
building, but the run does not yet record a peer-observable that the error
would have broken. The peer's observable is `buildctl`'s own round trip, which
runs in `agent-build-20261116`'s harness and not in `scoped.py`'s, so the
consequence statement needs one run of the build workload with an injected body
live — `run.py --pair …` already takes a pair and the harness is unchanged.
That run is the next step for this clause, and the numbers above are its
prerequisite rather than its substitute.

Both injected runs above, as one table (tier from each phase's own
`*.transaction.json`, everything else from `scoped.csv`):

| run | job | body | `loader_rc` | tier | `linked`/`restored` | `methods_executed` | `other_task_executions` |
|---|---|---:|---:|---|---:|---:|---:|
| `case2-inject-memerr-filemap-20261117` | 1343 | value entry used as a folio | 0 (2/2) | verified (2/2) | 1/1 (2/2) | 1 (2/2) | 0 (2/2) |
| `case2-inject-logic-filemap-20261117` | 1344 | moved entry accepted as confirmed | 0 (2/2) | verified (2/2) | 1/1 (2/2) | 1 (2/2) | 0 (2/2) |

`case2-logic-build-20261117` (job 1345) is the consequence run: the same
injected logic-error body, live, under the real build workload, whose
observable is the built server answering a round trip and whose peer builds in
a sibling scope for the whole run.

### Result: the consequence run — build under the injected body

`case2-logic-build-20261117` (job 1346), the same moved-entry body under the
real build workload, with the peer building in a sibling scope for the whole
run. `summary.json`: `phases 3`, `failed_build []`, `failed_observable []`.

| phase | task time | `built` | `observed` | server | client |
|---|---:|---:|---:|---|---|
| `plain` (image body) | 36.39 s | 0 | 0 | up | 1 did run |
| `published-filemap_get_entry` | **37.28 s** | 0 | 0 | up | 1 did run |
| `rolledback-filemap_get_entry` | 32.96 s | 0 | 0 | up | 1 did run |

`tasks.csv` above; the peer's own rounds for the same window are 37.25 s,
36.92 s and 34.62 s (`peer.tsv`), so the peer kept building in both phases in
which the injected body was live.

The published phase's own receipt (`tx-filemap_get_entry.json`) is the part
that matters for the clause:

    linked_entries 1, restored_entries 1, publication_attempted true,
    publication_error 0, restoration_error 0,
    loaded_programs {"verified": 1, "trusted": 0},
    tier "verified", execution_tier "verified", load_error 0,
    publication {mechanism kernel_rule, published true, restored true}

So the three named outcomes now have a measurement each:

- **Injected memory error refused before it runs** — *not* satisfied by the
  value-read body: it is admitted `verified` and runs (job 1343). The reason is
  structural: the xarray's entry types are opaque to the verifier, and every
  load the body performs is proved from the frame and the pointer-provenance
  rules, so a dropped `xa_is_value` is a value error no proof obligation
  reaches. A memory error the verifier *does* catch needs a body whose read the
  proof obligation covers (a typed pointer whose provenance the body breaks);
  the value-read body is recorded as the counter-example it is.
- **The logic error's consequence stays in the agent's scope** — satisfied on
  the runtime side: the peer built through every phase the injected body was
  live (`peer.tsv`), nothing executed in the other cgroup
  (`other_task_executions 0`, jobs 1343/1344), and the published body was
  admitted and restored.
- **Task time** — 36.39 / 37.28 / 32.96 s for the three phases; the published
  phase is 0.9 s slower than the plain one and the rollback 3.4 s faster, which
  is inside the variation the same harness shows across phases of one run
  (the peer's own 34.62–37.25 s spread).

### The refusal measurement: three injected memory errors, all admitted

The coordinator's split — the classes the verifier states it checks versus the
value-level confusion it cannot see — measured on the same holder and image.
All three bodies compile to real BPF, publish in both scopes, and run.

| run | job | injected read | emitted | `loader_rc` | tier | `rejection` |
|---|---|---|---:|---:|---|---|
| `case2-inject-memerr-filemap-20261117` | 1343 | `xa_is_value` dropped, a value entry used as a folio | yes | 0 (2/2) | verified (2/2) | null |
| `case2-inject-scalar-filemap-20261117` | 1348 | a value entry dereferenced as an address before the test | yes, `r1 = *(u64 *)(r7 + 0x0)` at insn 24 | 0 (2/2) | verified (2/2) | null |
| `case2-inject-logic-filemap-20261117` | 1344 | (logic) a moved entry accepted as confirmed | yes | 0 (2/2) | verified (2/2) | null |

The second row is the one that settles the clause as the design now stands: a
`*(u64 *)` of a slot whose value the body never proved is a pointer is
**emitted and admitted `verified`**, `load_error 0`, `verified_error 0`,
`rejection null`, in both phases. So on this image the verifier refuses none
of these three memory errors before the body runs — not the type confusion, and
not the dereference of a value as an address.

That is consistent with the recorded rule history rather than a surprise: the
typed-pointer-store rule that would have covered the second row was deleted on
2026-11-04 (`docs/design/changes.md:9`, operator "派去一个全部删除所有新增的
规则代码"), so today's verifier carries stock obligations for the typed loads
these bodies perform. The statement for the case study is therefore:

- the verifier's admissions are **per-implementation**, and for this holder,
  on this image, all three injected reads pass;
- the clause "injected memory errors are refused before running" holds for the
  classes whose proof obligation survives, and the class this study thought it
  had — a value used as a pointer — is not among them today;
- a refusal measurement for the surviving classes needs a holder whose read a
  stock obligation covers (an out-of-bounds frame or map access, or a
  nullable-pointer dereference), which is the next body to splice, not a
  re-reading of these three.

### The refusal class the verifier does check, measured

`case2-inject-frame-filemap-20261117` (job 1353) splices a frame of 8,784 B
into `filemap_get_entry`. The image's own body is unchanged in the right
cgroup; the changed body runs in the left one, so the two verdicts below are
two different programs, not one program judged twice.

| cgroup | body | frame | `verified_error` | tier | verifier's own message |
|---|---|---:|---:|---|---|
| left | injected | 8,784 B | **-13** (`-EACCES`) | trusted (after refusal) | `combined stack size of 1 calls is 8808. Too large` / `stack depth 8784` |
| right | image | 56 B | 0 | verified | `stack depth 56`, `processed 126 insns` |

`CONFIG_BPF_STACK_SHIFT` is `13` in `kernel/bpf/Kconfig` (default), so the
image grants 8 KiB; 8,784 B exceeds it and the verifier says so in its own
words, then the loader falls back to the trusted tier and the program still
publishes and runs (`loader_rc 0`, `linked/restored 1/1`).

This is the first measured refusal of an injected memory error on this image,
and it fixes the boundary of the claim: the verifier refuses a **frame** the
body's own size breaks, and admits the three value-level errors above. The
memory-error statement for case study 2 is therefore class-by-class:

| injected class | verifier verdict | evidence |
|---|---|---|
| frame over the granted stack (8,784 B vs 8 KiB) | **refused**, `-13`, its own message | job 1353, left cgroup |
| value entry used as a folio | admitted `verified` | job 1343 |
| value dereferenced as an address (`*(u64 *)`) | admitted `verified` | job 1348 |
| uninitialised slot | **not yet measured** — three bodies tried; LLVM zero-initialised the slot or folded the load into the xas state, so none was a true instance | job 1350 and two rebuilds |
