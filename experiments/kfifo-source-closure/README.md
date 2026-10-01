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

LLVM 19.1.1's BPF backend was run on the same LLVM IR closures in
`results/kfifo-source-closure-matrix-20261001/`. Its six codegen outcomes
matched LLVM 18.1.3 exactly: `bsrq` and dynamic `memcpy` still failed; the
other three closures emitted objects. This version check does not rule out
other compilers or later LLVM releases.

## One source method in KVM

`run-kvm.sh` goes one stage further for `__kfifo_out_linear`. It links the
BPF code emitted from the unchanged Linux C function with a small
experiment-only syscall entry that stores a `struct __kfifo` in an ARRAY map.
It removes the source object's unrelated Linux `.export_symbol` metadata and
unused symbol entries for linking; it compares the `.text` bytes before and
after this cleanup. The source method's BPF instructions are unchanged.

Run:

```sh
sh experiments/kfifo-source-closure/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-source-linear-<run>
```

The four-vCPU KVM run in `results/kfifo-source-linear-final-20261001/` loaded
the linked object as a component program. With `in=6`, `out=2`, `mask=7`,
the unchanged source method returned `(count=2, tail=2)` for a 2-byte limit
and `(count=4, tail=2)` for a 10-byte limit. The guest reported
`KFIFO_SOURCE_METHOD_PASS`; `console.log`, object and image hashes, compiler
logs, and unchanged `.text` byte dumps are in the result.

This is a **single source-derived stateful method** with a hand-written
experiment entry. It does not compile `__kfifo_init`, `__kfifo_in` or
`__kfifo_out`; it uses map fields, never dereferences the `data` pointer,
does not migrate a live kernel FIFO, and is not an automatically generated
complete object. The metadata cleanup is diagnostic build plumbing, not a
product componentizer step. Arena compat isolation is not involved in this
ARRAY-map run.

The same `run-kvm.sh` also emits an x86 object from the **same lowered LLVM
IR** for `__kfifo_out_linear` and links it to a small static native oracle.
The unchanged Kbuild IR calls `__x86_return_thunk`, so the oracle supplies a
user-space return stub; it also drops unrelated export metadata before
linking. In `results/kfifo-source-cross-target-20261001/`, both the native
guest process and the BPF component program returned `(2, 2)` for a 2-byte
limit and `(4, 2)` for a 10-byte limit on the same initial FIFO fields. The
raw guest output, binaries, hashes, and compiler IR are retained. This is a
two-case cross-target check of one source method. The x86 copy ran in guest
**user space**, not as a live Linux kernel method, and the test does not
establish full stateful-object takeover.

`differential_probe.bpf.c` and `differential_runner.c` extend this check to
512 deterministic valid FIFO states. The guest runner calls the x86 method
and the loaded BPF component method for each state, then compares the count
and tail. FIFO sizes range from 2 to 1024; the cases include empty and full
states, variable read limits, and explicit unsigned counter wraparound.
`results/kfifo-source-differential-20261001/console.log` records
`KFIFO_DIFF_PASS cases=512 seed=0x6b666966` from a four-vCPU KVM run. Both
copies still come from the same source closure, so agreement checks this
compiler path across two targets; it does not independently prove the Linux
method correct or solve pointer-bearing methods.

## Pointer-bearing source method

`run-pointer-kvm.sh` uses the unchanged `__kfifo_skip_r` method, whose source
reads `fifo->data` and then reads a byte through it. Its experiment entry
allocates a private arena page and places both the FIFO structure and byte
data in that page. It applies the same non-code export-metadata cleanup and
checks that the source method's `.text` bytes are unchanged.

```sh
sh experiments/kfifo-source-closure/run-pointer-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-source-pointer-<run>
```

In `results/kfifo-source-pointer-final-20261001/`, Clang 18.1.3 failed to
compile the experiment entry at the arena-to-generic pointer cast. Clang
19.1.1 compiled and linked it. The four-vCPU KVM verifier then rejected the
program with `R6 invalid mem access 'scalar'`: the unchanged method read the
`data` pointer field from an arena object, but its generated BPF did not
retain that field's arena pointer type. The raw Clang 18 failure, linked BPF
object, complete verifier log, image hash, and tool identities are in the
result. The method did **not** execute.

The contrast with `__kfifo_out_linear` narrows the missing compiler work:
owned pointer fields need generic LLVM IR address-space propagation across
loads and function calls before the BPF backend. This diagnostic does not
justify a kfifo-specific rewrite, a verifier exception, or a claim of full
stateful object takeover. Arena compat isolation is not verification.
