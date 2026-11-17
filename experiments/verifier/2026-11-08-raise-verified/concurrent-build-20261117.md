# 37 `objtool ... invalid 'Elf' handle` errors in one Native build

Job 927 (the Native rebuild) failed after 150 s with **37 identical errors**:

```
drivers/pci/msi/pcidev_msi.o: error: objtool [elf.c:1190]:
    elf_open_read: gelf_getehdr failed: invalid `Elf' handle
make[7]: *** [scripts/Makefile.build:289: drivers/pci/msi/pcidev_msi.o] Error 1
```

The object it named did not exist: the directory held `.api.o.cmd` and
`.api.o.d` only. `objtool` was handed a missing or truncated file.

## Cause: unconfirmed

The first reading - that job 926 (the KOPS class reader) built the same
`O=` tree at the same time - **does not hold**. KOPS's receipt timeline:

| Event | Time |
|---|---|
| 926 ended | 17:52:08.957 |
| 927 started | 17:52:08.997 |

They are 40 ms apart and do not overlap. 926's recorded steps are the
shared CMake compiler fixture and the Source unit make; its log contains no
`make -C <tree>`, no `O=/`, no `Makefile.build` and no `vmlinux` command.
The Native image was unchanged (4e83) through 926.

So the errors are real and reproducible-shaped (a missing object handed to
`objtool`), but this record does not name their cause. Two remain open: a
third writer in the tree at 17:47-17:52, and a Kbuild/objtool ordering fault
under `-j16`.

## What is certain

- not the source: the same tree built `kernel/bpf/verifier.o` in 12 s
  immediately after;
- not memory: `peak_tree_rss_kib` 3,087,660, `min_available_mib` 26,300;
- not the kernel change: 927 ran at parent `427b8a3ad0` / kernel
  `8be76251b`, before `6f62d6e8f` existed;
- retry is free: job 929 rebuilt the same target on the same tree at
  `REV=main` and **succeeded**, 0 errors, image at 18:07:52Z. No `rm` used.

## Practice kept

One `make` per `build/` tree at a time. It is cheap and it removes one
candidate cause; 929 satisfied it (submitted `--after 926`).
