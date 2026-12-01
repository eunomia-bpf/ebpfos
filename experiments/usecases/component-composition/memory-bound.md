# Bounding the packaging jobs by memory (2026-11-12)

The phobos-vt container was OOM-killed at 10:49 and 11:10 UTC (restart 7).
`census-unit` processes hold about 4.3 GiB each; two arms were being packaged
in parallel beside another workstream's units step, and the job list came from a
parent `make -j24`.

## What was actually unbounded

Both make entries and the preparation pool needed a bound. The first
`units.mk` change assigned `MAKEFLAGS` inside the makefile, which did not shrink
the current make's command-line `-j24`: the real concurrency control in job 529
observed eight children against a two-worker budget. Commit `f0a28198fe` instead
delegates the requested goals once to a child make with an explicit bounded
`-j`. The same control then observed exactly two children even when the caller
supplied `-j24 JOBS=1000 UNIT_JOBS=1000`.

`runtime/link/source_proposal.py` also inherited the parent's parallelism.
It now passes an explicit memory-sized `-j`. Both it and `units.mk` use the
shared `tools.common.memory_workers`: 4,608 MiB per unit, 12,288 MiB reserved,
and a wait when even one unit would spend that reserve. `census.prepare`
independently bounds its worker pool, so a direct caller cannot bypass the
policy with a larger `jobs` argument. Job 530 passed all six focused controls
in 27.29 seconds, including the actual make concurrency and memory sampler.

## The bound, measured

| reading | available | census-unit processes |
|---|---:|---:|
| before this turn's work | 56 GB | — |
| both arms packaging in parallel | 19–21 GB | 6 |
| lowest during the parallel pair | **13 GB** | 6 |
| one arm only | 31 GB | 6 |

Two arms at once drove available memory to 13 GB, one gigabyte above the
reserve, so the second arm was stopped and the pair now runs one at a time.
`tools/common.memory_jobs` computes **9 workers** at 51 GB free, which is the
"about 10 at once" the maintainer asked for (61 GB total, 12 GB kept free,
4.5 GB per unit).

Jobs now also write `memory-after.txt` beside `memory.txt`, so an overrunning
run leaves evidence of how far it went; before this, only the pre-run reading
existed.

The shared tree wrapper additionally samples its whole process tree once per
second into `memory.csv` and appends completed summaries to `memory.jsonl`.
RSS sums count shared pages per process; these are sampled RSS peaks, not a
cgroup high-water mark. Available-memory samples include peer jobs. Job 530
was stopped before its preparation pool started: its 140 retained samples
show a 1.432 GiB owned-tree peak while host available memory fell to 6.365 GiB.
Its raw samples remain at
`/workspaces/store/trees/edit-loop-native/raw/steps-verified-memory-bound3-20261112/memory.csv`.

## The 830 MB chain: what grows, measured (2026-11-12)

One `census-unit` of the 1,000-function, 830 MB pread chain grew about
0.1 GB per second to 24 GB and was still rising; that is what took the
container out twice. Measured on that exact unit
(`__x64_sys_pread64`, `compiled/5647/lowered.bc`), with RSS sampled from
`/proc/<pid>/status`:

| boundary (traced in the binary) | RSS |
|---|---:|
| `packageModule` entry | 292 MB |
| after `bindCpuCoordinates` | 297 MB |
| after `typeNames` | 301 MB |
| start of the import round, **1,088 pending imports** | 502 MB |
| growth while processing those imports | ~0.1 GB/s |

So the growth is entirely in the import round, and the round has **1,088
entries**, not the 192 declarations the chain's root names. Two retentions
were found and fixed (`749adde1e2`):

1. `discardUnusedNativeArguments` parsed the same source unit once per
   declaration (192 parses of one file), each in a fresh context. It now
   parses each file once into a bounded 16-unit cache, and the scan runs once
   instead of on every import round.
2. `loadProvider` parsed every provider into the *candidate module's* context,
   which retains each provider's whole type and metadata graph for the life of
   the call — 1,088 times over. Each provider now gets its own context and
   only a clone enters the target.

After both fixes the same unit peaks at **17.7 GB and runs past 5 minutes**
(my 900 s timeout killed it at that peak, so the true peak is at least 17.7 GB).
That is bounded and survivable one job at a time, but it is **four times the
4,608 MiB per unit that `tools/common.memory_jobs` assumes**, so the
admission bound is wrong for this chain: a width of 9 would reserve 41 GB for
work that needs up to 4× that. Until the per-unit cost is measured down, a
chain of this width must be packaged one arm at a time in the heavy group with
its peak recorded, as instructed, and its census width kept to 1–2.

The remaining cost is the import round's own work: 1,088 provider modules
have to be read and linked for one root. That is a property of the chain's
width, not of a leak, and the next lever is to import a provider once for all
the constants it answers instead of once per constant.

## The import round's width, measured

The remaining cost is the round's width, and it is fixed by deduping providers
per file, not by a smaller chain:

| quantity | count |
|---|---:|
| function declarations in the chain's one unit | 192 |
| external names it imports | 636 |
| **distinct provider files those names come from** | **80** |
| imports the round offers | 1,088 |

So 80 files answer 636 names, and the round reads and links a file once per
name — 13 times more work than the chain needs, each link carrying that file's
whole type graph into the target. Deduping by provider file is the next change;
it does not reduce the chain, it stops importing the same file 13 times.

## Two fixes measured, one accepted

| change | peak of the same census-unit | verdict |
|---|---:|---|
| none (before this turn's work) | 17.7 GB and rising | baseline |
| `GlobalDCE` over each provider before its link | **41.5 GB, then `std::bad_alloc`** | **worse**, reverted (`644a634773`) |
| import round sorted by provider file | measured as job 547 | pending |
| frozen per-arm IR: `discardUnusedNativeArguments` cached by file, scan once, per-provider contexts | ~13.4 GB in 2 min | kept (`749adde1e2`) |

The DCE result is the useful one: running a module pass over each of 1,088
providers costs more than the types it drops, so the retention is not
"unreachable definitions" — it is what `Linker::linkModules` merges and keeps
per link. That leaves the link count itself, which is what sorting by file
addresses.

## The kernel pin

The checkout now carries `82040911a4` ("USECASE: keep internal loops out of
external caller publication"), the commit main pins. VERIFIED performed the
`git submodule update kernel` with no job running, and the tree's Native image
was rebuilt from it (15:08). Every earlier number in this file was measured
against `74dc902d15`; they are honest for that commit, and a rerun from the pin
is required before any of them is compared with a pin build.

## Where the growth actually was, traced

The import round's RSS at every 50 imports (job 550, `EBPFOS_IMPORT_TRACE`):

| import | RSS | kind |
|---:|---:|---|
| 50 | 466 MB | body |
| 100 | 466 MB | body |
| 150 | **5.2 GB** | `const delayed_mntput_list` |
| 200 | 5.2 GB | `const have_nbcon_console` |

The jump is the first **constant**, and its file is
`compiled/5647/source.bc` — the *source-objects* module. That module is 22.6 MB
of bitcode and 112 MB of IR text (1,113 definitions, 1,558 globals), and
`provider()` returns it as a path, so the first constant re-parsed it: 22.6 MB
→ 112 MB of IR, per constant that file answers.

Fixed (`2fa8c82351`): the module already parsed into `objects` is cloned
instead of re-read. Measured effect on the same unit:

| | peak | first constant |
|---|---:|---:|
| before | 41.5 GB, `bad_alloc` | 5.2 GB |
| after | **6.1 GB, `SIGSEGV`** | 2.5 GB |

So the honest state is: the parse cost is gone and the peak fell 6.8×, but the
unit still fails, now with a segfault that follows the "Linking two modules of
different data layouts" warning for that same x86 source module linked into the
BPF candidate. The next step is that mismatch — the constant path links an
x86 module where the target is BPF — not another memory change.

## Two attempts at the cross-layout constant, both measured

| change | peak | outcome |
|---|---:|---|
| link the x86 source-objects module into the BPF candidate (committed) | **6.1 GB** | `SIGSEGV`, after the data-layout and triple warnings |
| build a BPF-layout data module holding the copied initializers (`555`) | **22.7 GB** | `bad_alloc` on the first constant |
| the plain link, re-measured on the committed tree (`558`) | **6.1 GB** | `SIGSEGV`, reproducible |

So the target-layout module is not the answer: constructing it copies the whole
x86 initializer graph into the candidate's context, which costs three times
what the link costs for the same work.

**The remaining defect is the link count, not the layout.** The candidate
declares 444 external constants, and each one links the same 1,558-global x86
module. The fix is to link that module **once** with every wanted name, so its
type graph is merged once instead of 444 times; that is a restructure of the
import loop's constant branch, and it is the next change.

## The fix, and the arm that finally packaged

| import strategy | peak | outcome |
|---|---:|---|
| per constant, re-parsing the source module | 41.5 GB | `bad_alloc` |
| per constant, reusing the parsed module | 6.1 GB | `SIGSEGV` |
| a BPF-layout data module for the copied initializers | 22.7 GB | `bad_alloc` |
| **one link per file, every wanted constant named on it** | **594 MB** | **exit 0, 44 MB object** |

`ebff7a55c7`. The candidate declares 444 external constants and each one
linked the same 1,558-global source module, so its type graph entered the
candidate's context 444 times; naming them all on one link merges it once.

With the fixed `census-unit` installed in the tree and the observer module
rebuilt for the pinned kernel, the generic arm packaged for the first time:
`inputs/usecases/specialization/generic/package/` written at 16:24, 4.6 MB of
entries, 72 defined symbols in the object, and the earlier
`.str.4.28224` undefined reference is gone (it was the base copy the
canonicalisation could not find). Other suffixed string externals remain and
are the next thing to check before a boot.
