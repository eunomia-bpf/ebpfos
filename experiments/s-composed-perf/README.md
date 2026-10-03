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
preserved the noinline callee. A mismatched return/argument ABI was rejected.
The scalar fixture is experimental code, not a hand-written replacement for
a Linux function. Host diagnostics do not establish execution.

## Measurement status

Native-call redirection is being implemented by lane R. The checkout at the
start of this experiment has no generic per-function substitution API, so
redirected-call cost and composed BusyBox time are not yet measured. Loaded
diagnostic probes are not substitutions. Native BusyBox time, direct-call
fixture execution and native call-graph boundary projections can be measured
independently; projected boundaries below are labelled as such.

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
| 9 admitted | 9 / 8 | 67 | 0 | 0 | 67 |
| 14 admitted | 14 / 13 | 121 | 8 | 0 | 129 |
| 50 admitted | 50 / 42 | 427 | 8 | 16 | 435 |
| 51 admitted | 51 / 44 | 442 | 8 | 16 | 450 |
| 163 codegen passes, including verifier failures | 163 / 138 | 2,530 | 16 | 312 | 2,546 |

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
  --coverage admitted51=results/r-scalar-root-20261003/full/coverage.tsv \
  --out results/s-composed-perf-native/boundaries
python3 experiments/s-composed-perf/test-boundaries.py
```

The guest driver also supports `/measure --busybox composed` inside a guest
where a substitution loader holds a verified route active; this label alone
does not establish substitution. The run must additionally record route
counts and the loaded set. Native-kernel-call cost, redirected-call cost and
composed BusyBox time remain unfinished until that real route is exercised.
