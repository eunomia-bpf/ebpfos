# Two `make` runs in one `build/` tree corrupt it

Job 927 (the Native rebuild) failed after 150 s with **37 identical errors**:

```
drivers/pci/msi/pcidev_msi.o: error: objtool [elf.c:1190]:
    elf_open_read: gelf_getehdr failed: invalid `Elf' handle
make[7]: *** [scripts/Makefile.build:289: drivers/pci/msi/pcidev_msi.o] Error 1
```

The object it named did not exist: the directory held `.api.o.cmd` and
`.api.o.d` only. `objtool` was handed a missing file while running it.

## Cause

Job 926 (the KOPS class reader) ran `make -j16` and job 927 ran the Native
`make -j16` **in the same `O=` tree at the same time** (`build/`). Kbuild's
per-object `.o`/`.cmd` bookkeeping is not concurrent-safe across two
independent `make` invocations: each deletes and rewrites the same
intermediate object, so one run's `objtool` sees the other's half-written or
already-removed file.

## What it is not

- not the source: the same tree built `kernel/bpf/verifier.o` in 12 s
  immediately after;
- not memory: the run recorded `peak_tree_rss_kib` 3,087,660 with
  `min_available_mib` 26,300;
- not my kernel change: 927 ran at parent `427b8a3ad0` / kernel
  `8be76251b`, before the `6f62d6e8f` commit existed.

## Rule

One `make` per `build/` tree at a time. The queue already serialises jobs on
a lane; it does not serialise a lane's job against the same tree's other
work. Retry is free (`make` rebuilds the missing objects); no `rm` is needed,
and none was used.

Job 929 is the same Native target at `REV=main` (kernel `6f62d6e8f`),
`--after 926`, so it starts with 926 finished and no competitor in the tree.
