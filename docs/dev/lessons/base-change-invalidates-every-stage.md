# A base change must invalidate every stage that reads it

Found 2026-11-14, jobs 839 and 841.

## The trap

`tools/aot/lower_unit.py` generated one make edge per lowering stage, and named
`$(NATIVE)` (`inputs/native.vmlinux`) as a prerequisite of exactly one of them,
`kernel-globals`. But `lower_stage.runner()` points the lowering run's
`native-image/vmlinux` at `$(NATIVE)` for **every** stage, and every compiler
stage's environment carries `EBPFOS_TYPE_BTF` or `EBPFOS_NATIVE_BUILD_TREE`
from it (codegen takes it as `--type-btf`).

So when another workstream relinked the base at 09:21, only `kernel-globals` and its
successors re-ran. Every other stage's `lowered.bc` kept the previous base's
type information, and the link produced an image that booted and then could not
load a single component:

```
libbpf: extern (var ksym) 'kmalloc_caches': incompatible types,
        expected [465] array , but kernel has [9024] array
pipeline bug: load 3/object-0.o: Invalid argument (-22)
```

All four definitions of the composition run classified as pipeline bugs, every
phase returned rc=0, and nothing published. The image's own boot check passed,
so the fault only appeared in the first run that used a component.

## The rule

A stage depends on the base exactly when its recipe names it. Derive that from
the recipe the pipeline already produced, do not assert it over the pipeline:

```python
named = definition.get('environment', {})
if name == 'codegen' or any(key.startswith('EBPFOS_NATIVE') or key == 'EBPFOS_TYPE_BTF'
                             for key in named):
    features += ' $(NATIVE)'
```

`codegen` must be named explicitly because it takes the base as a flag rather
than through the environment.

## The second half: do not `touch` a generated include

`$(T)/units/stages.mk` depends on `$(T)/src/index.json`, which `extract`
touches on every pass, and the rule ended with `touch $@`. make restarts when
an included makefile's mtime moves, so a pipeline run looped for ever:

```
regenerate rules -> touch -> restart -> extract -> touch index -> regenerate
```

Job 841 sat in that loop for 20 minutes with no unit producing anything. The
`touch` is redundant: `write_if_changed` already moves the mtime exactly when
the content differs, which is the only time a restart is wanted.

## How to recognise it

- The image boots and the boot receipt says `passed: true`, but a component
  run publishes nothing and its loader log has only two lines.
- `inputs/native.vmlinux` is newer than the units' `lowered.bc`.
- A pipeline step repeats "make... Entering/Leaving" with no unit stamps
  advancing.
## The same failure with no base change at all

Found 2026-11-19, job 1616.

`verified-inputs` names the PHONY target `native` (`tools/aot/tree.mk:67`, `:379`),
so every census, export refresh and live entry re-runs the native link, and
`tools/aot/build.py:300-301` copies the result over `inputs/native.bzImage` and
`inputs/native.vmlinux` through `_refresh` (`:106-114`), which compares only mtime and
size — not content. A relink of an unchanged source therefore rewrites both files with
new times and the same bytes.

Everything above then fires for no reason. `inputs/native.o` moves to the new time,
`inputs/prepared/preparation.csv` names it (`tree.mk:216`), and the whole census
preparation re-runs: 110,260 entries under `inputs/prepared`, about two hours of work
before the first guest starts. Measured on that job: 0 of 36,847 `lowered.bc` were
recompiled (the units were genuinely current), and the relinked vmlinux's `.BTF` was
byte-identical to the extraction taken 55 minutes earlier (`cmp`, 3,930,860 B). The
cost is entirely wall time.

**Recognise it by**: `inputs/native.*` newer than the units and newer than
`preparation.csv`, while `git status` on `kernel/` is clean and no unit's
`lowered.bc` moved. A relink log (`LD vmlinux.o`, `BUILD arch/x86/boot/bzImage`)
appearing inside a job that was asked only for a census or a live run is the tell.

The fix belongs in the `tree.mk` recipes (make `native` a file target, or copy through
a content check); it is not a verifier or pipeline rule, and the base's bytes did not
change either way.

## Section extraction can rewrite the input ELF

Network live retry 1619 refused the old boot record after another Native ELF
mtime change, to `1795129368954836023`, while the Native boot image and both
compiled image observations still matched. This write coincided with a BTF
extraction described by CORE; the exact extraction arguments were not retained
in the application evidence, so that timing alone does not establish its cause.

The [LLVM command guide](https://llvm.org/docs/CommandGuide/llvm-objcopy.html)
does establish a relevant trap: omitting the output operand makes
`llvm-objcopy` rewrite its input. `--dump-section` still performs the ordinary
object copying operations as well as writing the requested section. For
diagnostic extraction, supply an explicit unused object output, for example
`llvm-objcopy-18 --dump-section .BTF=section.raw input.vmlinux /dev/null`.
This keeps the input ELF available to measurement readers without generating
another retained image. Equal BTF sections establish section equality; they
do not establish equality of the complete ELF or compressed boot image.
