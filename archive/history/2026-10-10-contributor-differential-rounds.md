# contributor-differential — retained report and round record

Archived on 2026-10-10. These are historical snapshots; current work follows [the implementation plan](../../docs/implementation.md). No technical sections were removed. Paths in commands retain their original repository working-directory meaning; Markdown links are rebased.

<a id="status"></a>

## Original report: `archive/experiments/omp-differential/STATUS.md`

<a id="status-contributor-duty--differential-tests-of-compiled-closures"></a>
# contributor duty — differential tests of compiled closures

Duty (`docs/implementation.md`, contributor row): run the compiled closures against a
separate native Linux oracle and report any mismatch with the failing input.

<a id="status-2026-10-07-compiler-passes-regression-sweep"></a>
## 2026-10-07 compiler-passes regression sweep

Passing pilots re-run through the **current** C++ passes
(`plan/x86_ir_pass.cpp`, `sections/pass.cpp`, and each pilot's linker/pass
options; no pilot option or compiler change was added). Every pilot compiles
the unchanged source bodies from canonical `2d3e88d9f`, admits them with the
stock verifier in a real KVM guest, runs a separate four-vCPU native Linux
guest on the same 1,024 logical inputs, compares every returned value, byte
and post-state, and reloads the exact object in the canonical image.

Result: **32/32 documented-passing pilots match native with zero differences;
0 mismatches to report as defects.** 1024 paired cases per pilot, 23,680
compiled/stock-admitted/running function instances, 0 external source
implementations.

First naive invocation (no per-pilot flags) reported 13 "failures"; all 13
were missing pilot flags (`needs the source linker` / `source ABI driver` /
`memory-loop pass`), one (`kfiforecords`) a stale `write-contract` build
artifact — none a differential mismatch. Correctly-flagged reruns all pass.

| pilot | functions | admitted | running | cases | diffs |
|---|---:|---:|---:|---:|---:|
| fields | 2 | 2 | 2 | 1024 | 0 |
| buffers | 2 | 2 | 2 | 1024 | 0 |
| hchacha | 2 | 2 | 2 | 1024 | 0 |
| counters | 2 | 2 | 2 | 1024 | 0 |
| refcount32 | 2 | 2 | 2 | 1024 | 0 |
| refinc | 2 | 2 | 2 | 1024 | 0 |
| minmax | 3 | 3 | 3 | 1024 | 0 |
| nullwrites | 2 | 2 | 2 | 1024 | 0 |
| borrows | 4 | 4 | 4 | 1024 | 0 |
| clone | 6 | 6 | 6 | 1024 | 0 |
| inodecounts | 3 | 3 | 3 | 1024 | 0 |
| filemodes | 3 | 3 | 3 | 1024 | 0 |
| timewrites | 2 | 2 | 2 | 1024 | 0 |
| rtc | 3 | 3 | 3 | 1024 | 0 |
| rtcreturn | 2 | 2 | 2 | 1024 | 0 |
| vmaprot | 3 | 3 | 3 | 1024 | 0 |
| globalload | 2 | 2 | 2 | 1024 | 0 |
| loadtick | 3 | 3 | 3 | 1024 | 0 |
| loadexports | 6 | 6 | 6 | 1024 | 0 |
| queueinit | 2 | 2 | 2 | 1024 | 0 |
| bitmaps | 3 | 3 | 3 | 1024 | 0 |
| bitmapranges | 2 | 2 | 2 | 1024 | 0 |
| bitmapshifts | 3 | 3 | 3 | 1024 | 0 |
| bitmaparrays | 3 | 3 | 3 | 1024 | 0 |
| bytereader | 3 | 3 | 3 | 1024 | 0 |
| timespecarith | 3 | 3 | 3 | 1024 | 0 |
| population | 4 | 4 | 4 | 1024 | 0 |
| maskedwrites | 3 | 3 | 3 | 1024 | 0 |
| keyerasure | 3 | 3 | 3 | 1024 | 0 |
| kfifo | 4 | 4 | 4 | 1024 | 0 |
| kfiforecords | 7 | 7 | 7 | 1024 | 0 |
| kfifolinear | 9 | 9 | 9 | 1024 | 0 |

Raw per-pilot logs: `results/omp-sweep-<pilot>-20261007/` (`native-kvm.log`,
`bpf-kvm.log`, `admission-kvm.log`, `commands.json`, per-pilot summary JSON).
One command per pilot, e.g.:

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot refcount32 \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/omp-sweep-refcount32 \
  --results results/omp-sweep-refcount32-20261007
```

<a id="status-2026-10-08-type-closure-differential-sweep-and-two-admission-regressions"></a>
## 2026-10-08 type-closure differential sweep and two admission regressions

All 18 `archive/experiments/v-verifier` type-closure fixtures run against a separate
four-vCPU native Linux guest on the same logical inputs, compared value-by-
value and byte-by-byte, and reloaded with the stock verifier in a real KVM
guest: **18/18 match native, 0 differences each.** Raw runs are
`results/omp-v*`; each holds `native-kvm.log`, `bpf-kvm.log`, `summary.json`,
`commands.json`. Two admission failures first appeared as load rejections and
were traced to recent commits, not to the fixtures.

| fixture | functions | admitted | running | cases | diffs | results |
|---|---:|---:|---:|---:|---:|---|
| containers | 2 | 2 | 2 | 2048 | 0 | contributor-vf-containers / contributor-vh-containers |
| page-address | 2 | 2 | 2 | 2048 | 0 | contributor-vf-page-address |
| percpu-capacity | 2 | 2 | 2 | 2048 | 0 | contributor-vf-percpu-capacity |
| percpu-update | 2 | 2 | 2 | 2048 | 0 | contributor-vf-percpu-update |
| dynptr-access | 2 | 2 | 2 | 2048 | 0 | contributor-vf-dynptr-access |
| lists | 2 | 2 | 2 | 768 | 0 | contributor-vf-lists |
| flags | 2 | 2 | 2 | 2048 | 0 | contributor-vf-flags |
| bitfields | 3 | 3 | 3 | 1024 | 0 | contributor-vf-bitfields |
| tagged | 2 | 2 | 2 | 64 | 0 | contributor-vg-tagged |
| events | 5 | 5 | 5 | 16384 | 0 | contributor-vf-events |
| record-iterator | 2 | 2 | 2 | 1024 | 0 | contributor-vg-record-iterator |
| tree-first | 1 | 1 | 1 | 1024 | 0 | contributor-vh-tree-first |
| tree-next | 1 | 1 | 1 | 1024 | 0 | contributor-vh-tree-next |
| rcu-callback-lists | 4 | 4 | 4 | 2048 | 0 | contributor-vh-rcu-callback-lists |
| rcu-ordered-count | 2 | 2 | 2 | 2048 | 0 | contributor-vh-rcu-ordered-count |
| alps-alias-updates | 4 | 4 | 4 | 4352 | 0 | contributor-vf-alps-alias-updates |
| dynptr-views | 4 | 4 | 4 | 2048 | 0 | contributor-vf-dynptr-views |
| vma-notify | 3 | 3 | 3 | 4096 | 0 | contributor-vf-vma-notify |

Each fixture also needs its documented flags; the naive flagless run fails
six of them for missing flags (`tagged` needs `--pointer-low-bits
--private-tag-facts`, `record-iterator --memory-loops`, `tree-*`
`--pointer-low-bits`, `rcu-* --hardware-fences`/`--allow-root-inlining`), none
of which is a differential mismatch.

<a id="status-regression-1--private_scalar_ranges-tainted-every-dynptr-context"></a>
### Regression 1 — `private_scalar_ranges` tainted every dynptr context

`dynptr-access` rejected with `R0 unbounded memory access`. Commit `767bb03b`
added an undefined-context taint: `containsUndefined()` returned true on any
`isa<PoisonValue>` operand before checking intrinsic-ness. The dynptr fixture
builds a constant vector with `insertelement <N x i8> poison, x, 0` then
`shufflevector ..., poison, zeroinitializer`; the poison is a **vector lane
erased by the shuffle**, not scalar source data. Every dynptr context was
therefore tainted (`excluded_undefined_context=<all>`, `recovered=0` vs the
archived `recovered=6`; the archived `.so` byte-matches the archived
`final.bc` on today's input). Fix: refuse vector-typed values first in
`containsUndefined`. After the fix `recovered=6` with no exclusions, and
`test_finite_scalar_domains.py` still passes (9 controls, 1028 host cases).

<a id="status-regression-2--unconditional--fno-delete-null-pointer-checks-on-the-bpf-driver"></a>
### Regression 2 — unconditional `-fno-delete-null-pointer-checks` on the BPF driver

`containers` rejected with `cannot return stack pointer to the caller`. Commit
`63448dd1` added `-fno-delete-null-pointer-checks` to the BPF `build-driver`
command; on the BPF driver it carries `nonnull` into the linked module, which
lets O2 SLP-vectorize a pointer select in `container_closure_driver.c` into a
stack-returning form (95 vs 67 vector ops). The archived passing run had no
such flag on the BPF driver. The tree and RCU drivers do require it — their
documented passing archives use it and fail without it. Fix: apply the flag
only to `tree_closure_driver.c`, `rcu_callback_list_driver.c` and
`rcu_ordered_count_driver.c`; the native oracle keeps the kernel-style flag.

<a id="status-other-differentials"></a>
### Other differentials

- m2 pipe-limits: 2048 paired cases, 0 differences and 0 post-state
  differences over 2048×40 words; `compiled 2, admitted 2, running 2`
  (`results/omp-m2-pipe-limits-kvm-20261007`,
  `results/omp-m2-pipe-limits-canonical-20261007`).
- sc-static-calls: `run-closure.py` 1024 cases / 0 diffs; `run-ops.py` 7168
  cases / 0 diffs (commit `22cae35e` dropped brittle compiler-generated
  dispatcher-name assertions from `ops_runner.cpp`, keeping only the source
  bodies that are the closure contract).

<a id="status-whole-image-batch"></a>
### Whole-image batch

`archive/experiments/wk-whole-kernel` has now completed a whole-image run
(`results/wk-20261008T002802Z`): compiled 13,778/20,965, own-body admitted
1,056, closure-complete 989. The differential fixtures cross-check against it:
all 30 fixture functions appear in that denominator, but only
`is_mergeable_anon_vma` (lists) and `rb_event_length` (events) are
closure-complete there. The other 28 fixture closures are blocked by named
callees that the whole-image pipeline does not yet compile
(`blocking_callees`), not by a mismatch. A representative whole-image
differential therefore cannot yet be constructed from that closure-complete
set; the fixture sweeps above remain the execution evidence.

<a id="status-scope"></a>
## Scope

Each pilot proves only its documented subset (private borrowed storage,
private counter protocol, scalar ranges, …); this sweep establishes that the
current compiler passes did not regress those subsets, not new coverage.
The whole-image batch now has per-function admissions but few of its
closure-complete functions are executable fixtures, so no whole-image
differential is claimed here.
