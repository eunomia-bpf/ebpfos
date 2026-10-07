# contributor duty — differential tests of compiled closures

Duty (`docs/implementation.md`, contributor row): run the compiled closures against a
separate native Linux oracle and report any mismatch with the failing input.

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
python3 experiments/u-imports/run-write-closures.py --pilot refcount32 \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/omp-sweep-refcount32 \
  --results results/omp-sweep-refcount32-20261007
```

## Scope

Each pilot proves only its documented subset (private borrowed storage,
private counter protocol, scalar ranges, …); this sweep establishes that the
current compiler passes did not regress those subsets, not new coverage.
The whole-image batch (`experiments/wk-whole-kernel`) had not yet produced a
completed run with per-function admissions, so no whole-image differential is
claimed here.
