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
`KFIFO_LIFECYCLE_EXEC_PASS methods=3 cases=10`. LLVM folds the init
method's bit scan for this constant size; this case shows the three-source
method build can run together, but does not execute a variable bit scan.

The guest loader was copied from commit `59f89c7` into each untracked
result directory to avoid concurrent edits in the shared checkout. Each
result contains the IR stages, compiler output, full verifier or execution
console, object and image hashes. The entry is hand-written experiment
glue, so neither result is automatic complete-object componentization.
