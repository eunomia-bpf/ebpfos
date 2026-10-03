# Lane S: composed execution performance

Repository rules: [AGENTS.md](../../AGENTS.md). Architecture:
[design.md](../../docs/design.md). This experiment measures composed calls,
native/compiled path transitions and BusyBox command time in four-vCPU KVM.

## Linking

[`compose/link.cpp`](../../tools/componentizer/compose/link.cpp) resolves
compiled symbol declarations from supplied LLVM IR providers before native
import binding and BPF lowering. The existing whole-kernel splitter already
keeps same-IR direct-call closures together. The new linker covers separately
supplied source units and emits a call-site graph automatically. Both paths
use normal BPF subprogram calls inside a loaded root; compiled-to-compiled
edges do not pass through the native redirection mechanism. Composition
requires stock-verifier admission of the resulting root and closure, not
just separate admission of the inputs. Independent component state/epochs
are not merged. Arena compat safety is isolation, not verification.

```
sh experiments/s-composed-perf/check-link.sh .build/tools/s-composed-perf
```

Host diagnostic passed with Clang/LLVM 18.1.3: two separately compiled C
units linked; `s_entry -> s_mix` emitted a BPF subprogram relocation and
preserved the noinline callee. Reverse-order transitive providers resolve
automatically. Ambiguous providers and mismatched return/argument ABIs are
rejected, including a second import resolved by the same LLVM link operation.
That last regression reproduced an unchecked secondary ABI before `d247957c`.
The scalar fixture is experimental code, not a hand-written replacement for
a Linux function. Host diagnostics do not establish execution.

## Four-function live set, 2026-10-03

The harness now accepts a directory of real-argument providers, publishes
all of them, accumulates each route's counters, and drains all routes after
an arbitrary command. This uses R/M2's four proven scalar providers:
`__accumulate_pelt_segments`, `irq_fpu_usable`, `ksoftirqd_should_run`, and
`rcu_is_cpu_rrupt_from_idle`. Raw evidence:
`results/s-composed-perf-20261003/live-four-handler-clean/`.

| Path | Median ns/call | Calls/batch |
| --- | ---: | ---: |
| Native | 2.764 | 1,024 |
| Handler redirected to compiled source | 192.949 | 1,024 |
| Linked compiled caller to compiled source | 14.062 | 32 |
| Native after drain | 2.783 | 1,024 |

Each has 31 samples after two warmups, CPU 1 in a four-vCPU KVM guest,
`kvm-clock` throughout, and the same PELT result **189** for `(1,128,64)`.
The timer includes the source body, loop and clock amortization; the shorter
BPF batch has less clock amortization. The complete direct root passed the
stock verifier at **348,637/1,000,000** processed instructions, 1,182 JIT
bytes. Four real-argument providers passed at **3,289 / 34 / 7 / 22**
instructions. Every provider used zero maps; the source bodies and normal
verification remain intact. Arena compat isolation is not verification.

| BusyBox phase | Median ms/command | Min | p95 |
| --- | ---: | ---: | ---: |
| Native | 2.617 | 2.051 | 3.868 |
| Four-function composed | 3.340 | 2.213 | 5.388 |
| Native after drain | 3.264 | 2.393 | 4.411 |

Each has 21 samples after two warmups, tracing off, exact full output and
zero exit. The command window recorded **906 compiled entries / zero
fallbacks**; its phase-query processes and incidental kernel activity are
included. Sequential groups on a shared host do not establish the apparent
0.723 ms slowdown. The historical one-function numbers below used a
different image/run and are not a paired set-growth comparison.

The reusable build is `.build/kernel-s-perf`, source `.build/s-perf-src`,
with committed kernel `3a117fa64`, generated timer instrumentation and an
experimental direct-ftrace overlay disabled in this baseline. Image SHA-256
`2a6f69d4a0a23c7dddab19eab4f4c108b6a383a187338e4ece432fe4619d800a`.
The direct entry optimization is verified separately before landing. The
first discarded run (`live-four-handler/`) retained stale provider data and
stripped subprogram debug metadata: seal returned `-EXDEV` and libbpf
rejected missing function info. Ordinary LLVM constant-table lowering and
DCE remove the unused source table; the regenerated provider's executable
`.text` is **byte-identical** to M2's original PELT provider. The timer now
adds subprogram debug metadata when its input has been stripped, changing
no source instruction. All raw failures remain intact. Providers and IR
stay in `.build/tools/s-live-four` and `.build/tools/s-provider-entry`.

Reproduction uses `run-composed.sh IMAGE PROVIDER_DIRECTORY DIRECT_TIMER
__accumulate_pelt_segments RESULT_DIRECTORY`; a single provider file remains
supported. The latest completed historical 993-function selection is
**254 compiled / 99 individually stock-verifier admitted**, up **0 / 2**
from the previous 254/97 through `b1fe7f65`; its combined batch is not
reloaded or composed. The canonical matching-image cohort has since changed
to 999 functions and its full-set measurement is pending in M2. This
performance step changes census counts by **0 compiled / 0 admitted**;
four live provider admissions are separate from that census.

## Measurement status

Lane R's `5a5deabe` supplies the real-argument scalar substitution route.
All three call modes and BusyBox with the **one-function live set** are now
measured below. Larger admitted-name sets remain boundary projections:
pointer/aggregate diagnostic entries are outside this route ABI. Loaded
diagnostic probes are not substitutions.

## Live source-derived call costs and BusyBox

Raw evidence: `results/s-composed-perf-20261003/composed-final/`. The guest
has four online vCPUs; the call timer is pinned to guest CPU 1. The native
source is `__accumulate_pelt_segments` from unchanged `kernel/sched/pelt.c`,
compiled with Clang/LLVM 18.1.3. The live compiled set contains that one
function. Native, direct compiled and redirected batches all return **189**
for `(periods, d1, d3) = (1, 128, 64)`, including after route disable/drain.
This fixed-input differential is not a proof over all inputs.

| Source call mode | Calls per batch | Median ns/call | Min | p95 |
| --- | ---: | ---: | ---: | ---: |
| Native kernel | 1,024 | 2.754 | 2.754 | 2.842 |
| Redirected native entry → compiled source | 1,024 | 211.553 | 211.494 | 271.641 |
| Direct compiled caller → compiled source | 32 | 14.375 | 14.062 | 14.688 |
| Native after drain | 1,024 | 2.754 | 2.754 | 2.842 |

Each row has 31 samples after two warmups. Costs include the source body,
loop and clock amortization, rather than isolating the call instruction.
The native timer is generated from BTF and uses a typed indirect call to the
native address. Redirected mode uses the same native entry with R's route
active. The direct BPF caller is generated from the source function's LLVM
type and calling convention and uses an ordinary BPF subprogram call.
Its shorter batch amortizes the two clock reads less. A 1,024-call source
timer was rejected at **1,000,001 processed instructions**; the 32-call timer
passes at **348,637**, with 1,182 JIT bytes. The published real-argument
provider passes at 3,289 instructions. No verifier limit or analysis changes.

| BusyBox set | Median ms/command | Min | p95 |
| --- | ---: | ---: | ---: |
| Native | 3.298 | 2.111 | 7.050 |
| One-function composed set | 3.007 | 2.129 | 3.543 |
| Native after drain | 3.547 | 1.897 | 8.104 |

These are 21 samples after two warmups, all with zero exit and exact full
output for `busybox sh -c 'echo EBPFOS | cat; cat /hello'`. The median
difference is −0.291 ms (about −8.8%); sequential groups on a shared host do
not establish a slowdown or speedup. The preceding stable-clock run
(`composed-pvclock/`) had native/composed medians 2.083/2.163 ms, the opposite
ordering. Timings cover fork through waitpid with tracing off. The route recorded **160 compiled entries
and zero native fallbacks** between the BusyBox phase queries. Those queries
and scheduler activity contribute to the window; 160 is not an exact
per-command attribution. The kernel-call window recorded 33,806 compiled
entries and zero native fallbacks. The preceding stable-clock run recorded
33,800 compiled entries and four native fallbacks; those raw results are
retained. The delta includes
background scheduler calls as well as the 33 × 1,024 benchmark calls.

The timer image uses the saved kernel `860ca4a0` source with R's generic route
overlay (`3a117fa64`) and experiment-only generated timer instrumentation.
SHA-256: `3f0086542be8a946a0a2217846d8c4bc4bdfa5ff9093d8e4335e255d8417d3eb`.
It enables `NET`, `VIRTIO_MENU`, `VIRTIO_MMIO`, `HYPERVISOR_GUEST`, `PARAVIRT`
and `KVM_GUEST`; all four recorded phases use **kvm-clock**. Earlier runs
observed the TSC watchdog switching to HPET, which dominated short batches
(`composed-settled/console.log`). No clock-reliability override was used.

`generate-bench.py` emits only typed caller instrumentation, never a native
function body. It shares R's BTF signature parser. `time-source.cpp` emits
only the BPF caller using LLVM APIs. `publish-run.c` holds admission and
publication while an arbitrary command runs, then disables/drains the route.
The ordinary map lease remains enforced. An old provider failed sealing
because libbpf bound a stale readonly table as metadata. Ordinary LLVM
`function(dce),globaldce` removes its unused address references before
entry generation; the callee's executable `.text` remains byte-identical to
R's original provider. The regenerated provider has zero used maps and seals
normally. LLVM 18.1.3's direct object emitter failed with
`Not supported instr: <MCInst 26>` on this source; the existing componentizer
assembly path corrects the ALU32 register spelling and uses stock `llvm-mc`.
The complete generated instructions remain visible to the verifier; the raw
compiler failure is `composed-final/source-llc.log`. Failure logs
(`composed-one/`, `composed-32/`, `composed-private/`,
`composed-maps/`) are retained. Arena compat isolation is not verification.

## Verified KVM step, 2026-10-03

Clang/LLVM 18.1.3 compiled the fixture; the guest ran Linux 7.1.8 from
kernel `860ca4a0b403a18ce27a7244d7084b8bd0f6fff5`. Two images were used:

- Matching BusyBox census image, SHA-256
  `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`:
  native timing and boundary graph (`native-clean/`).
- Same source/config with `NET`, `VIRTIO_MENU`, `VIRTIO_MMIO` enabled,
  SHA-256 `8855ce2a6517888f62bfc5ee6504a492ac335b4d359a77f02245fe3b806ca0bf`:
  fixture execution and native timing (`net-virtio/`). The stock syscall
  test-run implementation is under `CONFIG_NET`; enabling networking also
  required virtio for this snapshot's `restricted_napi` link dependency.

Raw output is under `results/s-composed-perf-20261003/`; both successful
runs report four online CPUs, `S_MEASURE_RC=0`, and zero graph overruns/drops
on all four CPUs. Images, initramfs and build output remain in
`.build/kernel-s-perf` and `.build/tools/s-composed-perf`, outside results.
Both fixture objects pass the stock verifier (1,000,000 instruction budget):
direct 5,141 processed instructions / 149 JIT bytes; inline 15,370 / 127.
Each of 33 executions per object matches all 64 result bits against the C
oracle. This establishes fixture execution, not live Linux substitution.

| Measurement | Samples after two warmups | Median | Min | p95 |
| --- | ---: | ---: | ---: | ---: |
| Direct compiled call, scalar body + loop | 31 | 2.159 ns/iteration | 2.158 | 2.560 |
| Inline compiled control, same body + loop | 31 | 1.837 ns/iteration | 1.826 | 1.855 |
| Native BusyBox, matching image | 21 | 3.929 ms/command | 2.668 | 5.038 |
| Native BusyBox, test-run image | 21 | 6.576 ms/command | 2.273 | 9.282 |

The difference of the two BPF group medians estimates **0.322 ns added per
subprogram call** for this scalar fixture. Each program clocks a loop of
1,024 calls with `bpf_ktime_get_ns`, excluding test-run dispatch and context
copy. Unpaired groups and shared-host scheduling limit precision. This is
not the cost of every compiled kernel function, nor a native-kernel-call
measurement. BusyBox time is guest `CLOCK_MONOTONIC` from fork to waitpid,
including shell/process/pipe work. Every command exits zero and its full
output is checked. Tracing occurs only in a separate window. The wide spread
and different configs prevent interpreting the two native timing rows as a
performance regression.

The first raw run (`first/`) was terminated during excessive serial verifier
logging. `summary-log/` records the matching image's real test-run failure,
`rc=-524`: `CONFIG_NET=n` selects the upstream `-ENOTSUPP` stub. In
`native-matching/`, native timing completed but reboot printk interleaved
with the graph payload; `native-clean/` reran with printk disabled before
trace export. Failed raw output is retained without alteration.

## BusyBox boundary curve

`native-clean/trace.txt` has 30,192 visible calls, 899 names, 29,386 calls
with an observed parent and 806 whose parent is unobserved. The same native
graph is classified under the exact admitted-name sets from historical
matching-image runs. The sets are separate snapshots, not necessarily
nested. These are **projected** boundaries, not observed compiled execution;
synthetic admission does not establish admission with live arguments.

| Proposed set | Names / visible names | N→C | C→N | C→C | Crossing call edges |
| --- | ---: | ---: | ---: | ---: | ---: |
| Live scalar set, projected onto this native graph | 1 / 1 | 14 | 0 | 0 | 14 |
| 9 admitted | 9 / 8 | 67 | 0 | 0 | 67 |
| 14 admitted | 14 / 13 | 121 | 8 | 0 | 129 |
| 50 admitted | 50 / 42 | 427 | 8 | 16 | 435 |
| 51 admitted | 51 / 44 | 442 | 8 | 16 | 450 |
| 163 codegen passes, including verifier failures | 163 / 138 | 2,530 | 16 | 312 | 2,546 |

For an actual growing-name curve, `--cumulative` projects nested unions of
those historical sets: **9 → 15 → 50 → 52 names** produce **67 → 129 → 435 →
450 crossing calls**, with C→C counts **0 → 0 → 16 → 16**. The union's members
were admitted in different historical runs; the union itself is not admitted
or substituted in one guest. These rows are in the raw boundary tables.

Sparse compiled islands initially increase native/compiled boundaries. The
51-name set has 16 `chacha_block_generic → chacha_permute` calls whose two
endpoints are admitted names; that direct edge already lives inside the
splitter's compiled closure. Such an edge needs no native redirection when
the closure is actually substituted. Full compilation of all graph-visible
endpoints would leave zero crossing edges among those observed endpoints;
that ideal is not achieved. Unknown-parent roots, inlining, uninstrumented
calls and compiled closure members outside the named sets limit the
projection. Returning boundary calls also transition back: twice the
crossing-call count is the corresponding entry-plus-return projection.
Dynamic indirect edges are visible to tracing but still need callback
resolution or a typed boundary before direct linking. Arena isolation is
not verification, and none of these counts is D_L.

The exact input coverage paths and weighted edges are recorded in
`native-clean/boundaries/{boundaries.md,boundaries.tsv,edges.tsv,roots.tsv}`.

## Reproduction

```
sh experiments/s-composed-perf/run-guest.sh \
  .build/kernel-s-perf/arch/x86/boot/bzImage results/s-composed-perf-new
python3 experiments/s-composed-perf/summarize.py \
  results/s-composed-perf-new --report results/s-composed-perf-new/timing.md
S_NATIVE_ONLY=1 sh experiments/s-composed-perf/run-guest.sh \
  /path/to/matching/bzImage results/s-composed-perf-native
python3 experiments/s-composed-perf/boundaries.py \
  --trace results/s-composed-perf-native/trace.txt \
  --compiled-file live_scalar=results/s-composed-perf-20261003/composed-final/compiled-set.txt \
  --coverage admitted51=results/r-scalar-root-20261003/full/coverage.tsv \
  --out results/s-composed-perf-native/boundaries
python3 experiments/s-composed-perf/test-boundaries.py
```

To repeat source-derived measurements, build a cached minimal variant with
R's route and KVM clock enabled, then add generated instrumentation without
editing the native target or call sites:

```
sh experiments/s-composed-perf/build-bench-kernel.sh \
  /path/to/kernel-src .build/kernel-s-perf .build/tools/s-bpftool/bpftool \
  __accumulate_pelt_segments
sh experiments/s-composed-perf/build-source-timer.sh \
  /path/to/abi.bc __accumulate_pelt_segments .build/tools/s-source-timer 32
opt -passes='function(dce),globaldce,verify' /path/to/abi.bc \
  -o .build/tools/source-clean.bc
python3 tools/componentizer/function_route/entry.py \
  --vmlinux .build/kernel-s-perf/vmlinux \
  --bpftool .build/tools/s-bpftool/bpftool \
  --abi .build/tools/source-clean.bc --output .build/tools/provider.o \
  __accumulate_pelt_segments
sh experiments/s-composed-perf/run-composed.sh \
  .build/kernel-s-perf/arch/x86/boot/bzImage .build/tools/provider.o \
  .build/tools/s-source-timer/source-direct.o __accumulate_pelt_segments \
  results/s-composed-perf-new-composed
python3 experiments/s-composed-perf/summarize-composed.py \
  results/s-composed-perf-new-composed \
  --report results/s-composed-perf-new-composed/perf.md
```

Inputs and generated IR/objects live in `.build/`; raw logs/configs/tables
live under `results/`. Use side-effect-free scalar targets and their valid
inputs for this instrumentation. The native kernel helper is experiment-only
and is not added to the pinned kernel source. The existing minimal x86 archive
list is the build helper's default; `S_KERNEL_LINK_OBJECTS` supplies another
build's list. This lane changes the historical full census by **+0 compiled /
+0 diagnostic admissions**; it measures real calls and command time for the
current safe live subset. Larger-set substitution and its measured boundary
curve require the corresponding typed routes and live-argument admissions.
