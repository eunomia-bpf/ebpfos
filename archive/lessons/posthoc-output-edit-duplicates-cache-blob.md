# A post-hoc output edit retained the cache's first copy

A command cache that stores an output when the command returns keeps the
pre-edit bytes. Rewriting that file afterwards does not update the record, so
the cache holds one blob per version and the file consumers read is no longer
the file the record names.

## What happened

On 2026-11-05 LIVE [234cd85765](https://github.com/eunomia-bpf/ebpfos/commit/234cd85765)
retired DWARF from retained Source compiler objects. The strip ran in
`tools/componentizer/whole_kernel/compile_source.py` after `runner.lower` had
returned, while the `lower/codegen` command record had already stored the raw
object. `tools/aot/test_compile_class.py` asserts that every blob in the unit
cache is one of the retained source, final IR or object files; it failed on
main with two extra ids and passed at the parent `23c717dc8d`.

The two extras were the unstripped twins. `llvm-objcopy --strip-debug` maps
`19b4fd2b…` (2736 bytes) to `442a55e5…` (1368 bytes) and `06dd8af0…` (3008
bytes) to `c8f84959…` (1456 bytes), which are exactly the objects the run
retained. The objects themselves were correct; only the record identity was
duplicated, once per compiled unit.

Two further effects followed the same boundary. Restored hits carried the
recorded raw object, so a warm run and a cold run handed consumers different
bytes for the same unit. The consumer strip then also ran on controller
fixtures whose `program.o` is not ELF at all, so `llvm-objcopy` aborted those
tests before their real assertions.

## Root cause

The strip was placed on the consumer side of a cache whose value is the
producer's output. Nothing re-derived the stored identity after the file
changed, so the record and the run directory disagreed. Any transform applied
outside the store boundary duplicates blobs and diverges warm from cold.

## Options and trade-offs

Strip in the consumer and accept duplicate blobs; strip in the cache and lose
the producer's raw bytes; or let the producer name its output transform so the
cache stores exactly what a hit restores. The first keeps the raw object for
any later consumer that wants DWARF but costs one extra blob per unit and makes
reuse inconsistent. The second is cheap but silently removes raw bytes that a
future consumer may need. The third keeps one identity per file, keeps raw
bytes only where a producer asks for them, and leaves the strip text next to
the decision that needs it.

## Decision and rule location

LIVE [c0109d0675](https://github.com/eunomia-bpf/ebpfos/commit/c0109d0675)
adds `Cache.output_transforms`: a command kind names a finalizer, the finalizer
runs on the successful output before the blob is written, and a hit restores
those same bytes. `compile_source` registers `lower/codegen` with
`pack_object(..., compress=False)` and deletes its consumer-side strip.
[tools/eval/whole_image/cache.py](../../tools/eval/whole_image/cache.py) holds
the mechanism and
[tools/componentizer/whole_kernel/compile_source.py](../../tools/componentizer/whole_kernel/compile_source.py)
the single registration.

Proof after the change: `tools/aot/test_compile_class.py` 9 passed (7 failed
at `78bfdf537f`), `test_cache.py` with `test_batch.py` 17 passed, the compiler
suite 55 of 56 with only the pre-existing `scope__test_loops` refusal, and the
source-set run's cache holds exactly one blob per retained source, final IR and
object, with no debug sections in any of them. Extract at
`results/test-host-20261105T044657Z/followup-20261105T0935Z/`.

Streaming submission is a separate consequence of the same producer, not this
trap: `df96a8d2fb` submits only `jobs` units up front, so the scratch-loss
fixture that waits for three submissions runs at `jobs=3` instead of `jobs=1`.