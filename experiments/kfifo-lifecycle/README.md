# Three source-derived kfifo methods in one program

This experiment combines LLVM closures extracted from unchanged Linux
`kernel/lib/kfifo.c`: `__kfifo_init`, `__kfifo_in`, and `__kfifo_out`.
The experiment-only compiler steps lower the observed x86 `bsrq` to `ctlz`
for init and expand dynamic `llvm.memcpy` for in/out. LLVM links and inlines
the three methods into one BPF entry. The FIFO and buffers live only on the
entry's stack; there is no persistent object, migration or live handoff.

Run either case:

```sh
sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dynamic-<run> dynamic
sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-fixed16-<run> fixed16
sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch-<run> dispatch
sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch32-<run> dispatch32
sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch64-<run> dispatch64
sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch128-<run> dispatch128
sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch256-<run> dispatch256
sh experiments/kfifo-lifecycle/run-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-lifecycle-dispatch256map-<run> dispatch256map
```

The dynamic case accepts FIFO sizes 2–16 from the request. Its optimized
entry retains `llvm.ctlz.i64`, but in the four-vCPU KVM run at
`results/kfifo-lifecycle-dynamic-20261002/` the stock verifier rejected a
byte read at the end of a 16-byte stack buffer: `invalid read from stack
R6 off=0 size=1` after 13,222 processed instructions. **No dynamic-size
lifecycle operation executed.**

The fixed-size control uses the same kernel image and fixes capacity at 16
before optimization. `results/kfifo-lifecycle-fixed16-20261002/` loaded and
executed ten request cases, reporting
`KFIFO_LIFECYCLE_EXEC_PASS methods=3 cases=45`. LLVM folds the init
method's bit scan for this constant size; this case shows the three-source
method build can run together, but does not execute a variable bit scan.

The `dispatch` experiment accepts every request size from 2 through 16.
Its **hand-written** entry groups sizes by `__kfifo_init`'s power-of-two
rounding rule, then calls the unchanged source methods in four constant
capacity branches (2, 4, 8, 16). Standard LLVM inlining needed a higher
cold-callsite threshold to specialize every branch; LLVM then folds each
constant-size init computation. On the same kernel
image, `results/kfifo-lifecycle-dispatch-20261002/` passed the stock
verifier and executed 45 cases: each size with zero, size-length, and
32-byte requests, with returned masks, counts and individual bytes checked.
The program section grew to 3,272 bytes, versus 840 for fixed capacity and
1,432 for the rejected ordinary dynamic-capacity entry. Those sizes are
the entry sections, not entire ELF files.

This proves finite, visible specialization can cover this small capacity
domain without changing verifier rules or BPF bytecode. It does **not**
prove an automatic specialization rule, scalability to large capacities,
or the broader Linux API: the normalization and branch list are manual
experiment glue, and all state remains stack-local for one call.

The same finite-dispatch probe also ran with 32-, 64- and 128-byte maximum
capacities in the same KVM image. Each size from 2 to the maximum was tried
with zero, size-length and twice-maximum requests. Full returned bytes were
checked inside the BPF entry, and the runner checked counts and masks.

| Maximum capacity | KVM cases | Entry section bytes | Result directory |
|---:|---:|---:|---|
| 16 | 45 | 3,272 | `results/kfifo-lifecycle-dispatch-20261002/` |
| 32 | 93 | 6,064 | `results/kfifo-lifecycle-dispatch32-20261002/` |
| 64 | 189 | 3,568 | `results/kfifo-lifecycle-dispatch64-20261002/` |
| 128 | 381 | 4,584 | `results/kfifo-lifecycle-dispatch128-20261002/` |

All four loaded on the stock verifier and executed. The non-monotonic
section sizes are the observed LLVM 19 outputs for these exact inputs;
they do not establish a general cost bound. The per-capacity branches and
large cold-callsite inlining threshold remain experiment choices, and this
does not address persistent state or a whole-kernel automatic planner.

At maximum capacity 256, LLVM 19.1.1 stopped **before verifier load** with
`Looks like the BPF stack limit is exceeded` for the stack-local data,
source and destination buffers. The raw IR and compiler errors are in
`results/kfifo-lifecycle-dispatch256-20261002/`; `summary.txt` records
`kvm_executed=no`. No stack or verifier limit was raised. This is the first
observed carrier boundary of this particular stack-local specialization
shape, not a proof that 256-byte FIFOs cannot be components with an owned
heap representation.

An independent 256-byte carrier probe places the three byte buffers in one
768-byte ARRAY map value and keeps the FIFO descriptor local to the call.
This changes only the data carrier; the same three source-derived methods
and finite dispatch remain. LLVM 19.1.1 turns eight of the expanded byte
copy loops back into `llvm.memmove` calls during optimization, then the BPF
backend rejects the unsupported built-in before verifier load. The raw IR
and codegen error are in
`results/kfifo-lifecycle-dispatch256map-20261002/`, with `kvm_executed=no`.
Disabling LLVM's memcpy and memmove loop idioms did not remove these calls
in a separate diagnostic IR run. This ARRAY map provides a larger buffer,
not component isolation or verification; no persistent ownership claim is
established by this negative result.

The guest loader was copied from commit `59f89c7` into each untracked
result directory to avoid concurrent edits in the shared checkout. Each
result contains the IR stages, compiler output, full verifier or execution
console, object and image hashes. The entry is hand-written experiment
glue, so neither result is automatic complete-object componentization.
