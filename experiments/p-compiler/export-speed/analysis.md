# Parallel export qualification

The question is whether A can load distinct real rung1 functions concurrently
without changing the objects, per-function verdicts or result receipts.

The 128 inputs come from task3's retained batch000, using its native image,
configuration and retained engine, and the same newly built exporter binary
for both arms. This is a diagnostic cohort, not the selected six-rung campaign.
The guest had 1 GiB RAM and four vCPUs. Serial used one loader; the parallel arm
used two forked workers. Both used the production loader and JIT exporter.
No verifier rule, budget or acceptance check changed.

| Arm | Seconds | Peak job RSS bytes | Guest count |
| --- | ---: | ---: | ---: |
| Serial | 213.715 | 1027932160 | 1 |
| Two load workers | 120.013 | 1255485440 | 1 |

All final object bytes, function records, manifests and receipt result fields
match. Commands truthfully differ by the load-worker option. Only the kernel's
nondeterministic verification-time line is normalized in rejection text; raw
logs remain retained. Worker timestamps demonstrate two overlapping object
admissions in the same guest. Wall time improves 1.78 times for this sample.

Job49 completed both guest arms, but comparison initially stopped at Python's
131072-byte CSV field limit. The production collector already lifts that
library limit. The diagnostic now does the same, and light job57 completed
comparison on the unchanged guest artifacts with zero differences.

The existing cross-guest probe also compared 32 real inputs with zero result
differences: serial 27.202 s versus two guests 19.148 s. Its raw report is
/workspaces/store/export-speed-rung1-probe-v2/comparison.json.

The census entry point now defaults to available-memory guest concurrency and
two load workers per guest. --jobs 1 --load-jobs 1 restores serial execution.
The lower-level exporter remains serial by default for retained-driver replay.
The comparison explicitly selects one loader for its serial arm.

This does not prove a full-rung time or qualify the new campaign kernel.
The retained full-batch replay stopped on independent missing native bindings,
and REPRO has separately observed verifier-state OOM. Those failures are not
hidden by the loader pool. Current acceptance remains with REPRO and TEST.

## Collector memory

The next cost was retaining complete data that the host did not need.
Native symbol consumers copied the whole ELF and every section, even DWARF.
The verdict collector decoded complete CSV batches, retained every restored
body and log, repeatedly published the same guest logs, and built complete
CSV strings again. These paths are now streamed or limited to one object;
the native metadata reader loads only symbol/string/index tables.

Light job79 passed 41 existing export, ELF link/editor and cache tests.
A warm replay found 126 hits and two original non-cacheable records:
task_view_free and task_view_release_work had verified_error=-28 and final
load_error=0. The test refused to launch a guest. Cache eligibility did not
change, and these retained diagnostic verdicts are not campaign results.

Light job81 replayed the actual retained KVM outputs for all 128 units through
the old and new host collectors, with fresh diagnostic caches. No programs
were loaded. The existing aot_verdict_executed counter counts misses in this
replay, not new BPF executions. Both paths produced identical final objects,
function records, manifests and receipt result fields. The 126 eligible
cache keys and records also match after normalizing only their run origins.

| Host replay | Seconds | Peak RSS bytes | New guests |
| --- | ---: | ---: | ---: |
| Old collector | 6.038 | 509972480 | 0 |
| Streaming collector | 6.037 | 94310400 | 0 |

Peak RSS falls about 81.5 percent in this sample. This establishes bounded
per-object payload handling, not attribution of the historical 17.7 GB PID:
that process's identity is still unknown. Metadata remains proportional to the
batch's number of functions and symbols; it does not retain whole native
debug sections or all verifier text and restored bodies.

The four-worker actual KVM probe also passed byte and record comparison:
127.160 s, 1272393728 peak RSS bytes, four overlapping load workers. It did not
improve on two workers here, so the default remains two. Measurements used a
shared host, not an isolated timing environment. The two- and four-worker
load windows were about 98 s; further host micro-optimization is not the
dominant load-time opportunity in this cohort.

Raw memory comparison: /workspaces/store/export-collector-stream-128-raw.
Four-worker comparison: /workspaces/store/export-speed-load-pool/qualification-128-four.
The running campaign snapshots, kernel pins, imported task3 producers and
their tools were not changed.


## Incremental runtime builds and job-end reports

The build review found two remaining ad-hoc builders: build_export built its
own libbpf plus four artifacts, and component_version forced make -B before
relinking its library. Both now select existing CMake/Ninja SDK targets.
build_all's earlier batch build still called install per target, which built
each target again. Its one CLI call now builds and publishes all targets.
Ninja owns independent compilation, including PIC/native libbpf dependencies.

Light job 104 passed 26 existing host tests and four subtests. The first run's
one failure was a harness still naming the removed private archive; it now
uses the shared libbpf target. Receipt hooks retain per-function records but
scan JUnit/measurement folders once at the outer job's completion, after the
session writers finish. Nested measurement calls defer to that owner.
Configured references to the same JUnit file share one parse per refresh.

Light job 105 compared all five runtime artifacts against the committed old
helpers on the same kernel (build.json). export, image_export, smoke.bpf.o and
symbols.bpf.o are byte-identical. An initial use of the generic C object recipe
added BPF unwind metadata; the final CMake command preserves the old BPF flags.

libcomponent.so differs only in .debug_info, .debug_line, .debug_line_str,
.debug_str, .debug_str_offsets and the GNU build-id. Every other ELF section,
including code, data, symbols and relocations, matches byte for byte.
The debug paths refer to CMake's captured sources/build directory. This is
not a claim that that library's complete ELF bytes match.

The retained old helper took 31.899 seconds; the first CMake helper calls took
5.602 seconds and the repeated calls 2.855 seconds. The CMake directory already
contained earlier qualification outputs, so the first call is not a clean
toolchain build comparison. Repeated calls left every artifact's inode and
mtime unchanged. No BPF program or new guest was loaded by this diagnostic.
Raw outputs: /workspaces/store/runtime-cmake-comparison-final.
