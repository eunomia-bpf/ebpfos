# Unchanged Linux kfifo C closure probe

This is a compiler feasibility probe for one small stateful Linux C object,
not a component package or takeover. It leaves `kernel/lib/kfifo.c` and the
shared componentizer untouched. The script replays a **Clang** Kbuild saved
command for that unmodified source, uses the existing x86 LLVM front end to
extract six method closures, then asks the LLVM BPF backend for objects.

Run:

```sh
sh experiments/kfifo-source-closure/run.sh .build/m3-nullblk-x86_64 results/kfifo-source-closure-<run>
```

The output keeps the exact source, Kbuild command, front end and pass hashes;
tool identities; generated IR; and raw compiler logs. The default
`.build/kernel-x86_64` is a GCC build, so this script requires a Clang Kbuild
output. It records compiler stages only: no BPF object was loaded by the
verifier and no KVM execution is claimed unless code generation succeeds and
a separate execution probe is added.

On 2026-10-01, the unmodified source reached LLVM IR and all six selected
closures passed the generic x86 lowering pass. BPF code generation then
failed on `__kfifo_init` because `bsrq` inline assembly remained, and on
`__kfifo_in` and `__kfifo_out` because their runtime-length `memcpy` calls
were unsupported by the backend. Three smaller closures
(`__kfifo_out_linear`, `__kfifo_skip_r`, and `__kfifo_len_r`) emitted BPF
objects. Those objects retain unrelated `.export_symbol` records with
unresolved references, and none is a loadable program entry; code generation
is not verifier admission. This exposes two generic compiler tasks for
stateful C: a semantic lowering for bit scans and a verifier-compatible
bounded memory-copy lowering. Neither is solved by hand-writing kfifo
methods or by increasing verifier budgets. The raw run is
`results/kfifo-source-closure-20261001-final/` (untracked).
