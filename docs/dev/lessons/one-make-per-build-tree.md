# One make per build tree, and compiling one object counts

**Trap.** `build/` is one directory tree that Kbuild mutates in place. Two
`make` invocations against it at the same time interleave their writes: one
rewrites `tools/objtool/objtool` or `libsubcmd` while the other's recipe is
still reading them, or one deletes a `.o` that the other just produced.

Seen on 2026-11-17 (VERIFIED workstream). A Native rebuild (`job 936`, 23:47:37 →
23:57:32) failed with

```
.vmlinux.export.o: error: objtool [elf.c:1190]: elf_open_read:
  gelf_getehdr failed: invalid `Elf' handle
make[4]: *** [.../scripts/Makefile.vmlinux:13: .vmlinux.export.o] Error 1
make[4]: *** Deleting file '.vmlinux.export.o'
```

`.vmlinux.export.o` did not exist at all afterwards — only its `-save-temps`
siblings (`.bc`, `.i`, 23:57:30) did, so objtool was handed a missing file.
The other writer was the workstream's own `make -j16 kernel/bpf/verifier.o`, run at
23:22, 23:30 and **23:57** to check a `verifier.c` edit. That last one's
output shows `DESCEND objtool` / `DESCEND bpf/resolve_btfids` / `INSTALL
libsubcmd_headers`: it rebuilt the **build tools**, which is exactly the
interleaving that breaks a concurrent link. Rebuilding the same object alone
afterwards succeeded (3,863,032 bytes), so the recipe and the sources were
fine.

An earlier failure of the same shape (2026-11-17, `job 927`, 37 objtool
errors) was left with its cause unconfirmed and the practice kept anyway.

**Rule.** Before starting a `make` on a `build/` tree — including a one-object
check like `make -j16 kernel/bpf/verifier.o` — confirm no queued job is
building that tree, and do not submit a tree job while such a make runs. The
check costs one command:

```sh
PUEUE_CONFIG_PATH=/workspaces/store/queue/pueue.yml pueue status --json |
  python3 -c "import json,sys; d=json.load(sys.stdin); \
  print([k for k,v in d['tasks'].items() if list(v['status'])[0] in ('Running','Queued')])"
ps -eo args | grep -c '[m]ake -C /workspaces/repository/kernel'
```

Note that `pipeline_run.sh` deliberately holds **no lock** ("an exclusion
exists only where two processes write the same file"), so it will not stop a
second writer; the check is the writer's own.

**Evidence.** `experiments/verifier/2026-11-08-raise-verified/` census 934
job 936's `raw/steps-verified-native-negofs-20261117T2100Z/native.log`.
