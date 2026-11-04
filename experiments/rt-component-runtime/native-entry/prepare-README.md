# Release unpublished candidate programs after a verifier refusal

`--busybox-prepare` runs the existing eleven original BusyBox entries in two
independently switched components. A third, unpublished preparation loads
three original filesystem programs, then attempts original `calc_wheel_index`
in its actual kernel entry context. Its scalar output pointer remains refused.
The new compiled C program journal immediately releases the loaded prefix,
keeps its epoch history, retries with fresh maps and rejects stale cleanup
after descriptor-number reuse. The published primary journal stays unchanged.

[Analysis](prepare-analysis.md), [ownership history](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/preparation.csv),
[checks](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/checks.csv), [verifier results](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/primary-verifier.csv).
The timer receives no additional replacement credit. Its separate buffer replay
is compared with native timer inputs collected during BusyBox terminal reads.

```sh
python3 experiments/rt-component-runtime/native-entry/run.py --busybox-prepare \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/rt-candidate-preparation
python3 experiments/rt-component-runtime/native-entry/extract_multi.py --prepare \
  --run results/rt-candidate-preparation --out /tmp/rt-candidate-tables
```

Image and frozen compiler prerequisites are those of the preceding
[two-component run](multi-README.md); the retained original `kernel/time/timer.o`
is read in place. Python orchestrates the existing C++ source/field tools and
LLVM pipeline. `program_batch.c` owns program descriptors; C++ prepares objects,
transports requests and checks observations. No journal snapshot is restored.

A journal is zero-initialized once and has one serialized owner. Its eight
slots are owned storage, not a limit on source work. Each successful append
advances the epoch. Release closes in reverse order, clears successful slots
and advances the epoch only after the prefix is empty. A failed close retains
the cursor and blocks another append until release completes. A failed BPF load
records its original error separately from a cleanup error and invokes release.
A stale epoch changes nothing; exhausted epochs refuse before an effect.
Preflight capacity/epoch refusals leave ownership unchanged. This fixture
tests successful closes, not a close-failure/recovery schedule.

This API owns unpublished program descriptors only. It cannot release a live
registration or prove that deferred program retirement has completed. BTF,
maps, instruction buffers and ELF preparation have separate owners. Fresh
preparations use fresh writable maps, preserving exclusive ownership. General
source effects and incompatible all-user layout migration remain open.
