# Program descriptor publication adds a filesystem boot dependency

The early boot control called `kern_sys_bpf(BPF_PROG_LOAD, ...)` before
`workqueue_init()` and normal initcalls. A real four-vCPU KVM guest faulted
at `__anon_inode_getfile+0x5b`, writing to address `0x120`, with
`__anon_inode_getfd`, `bpf_prog_load` and the test boot driver in the stack.
PID 1 then panicked. Raw evidence is
`results/px3-bootstrap-loader-20261010-01/linux-console.log.gz`.

The source explains the additional dependency: after `bpf_check()` and
runtime selection, `bpf_prog_load()` publishes a file descriptor using an
anonymous inode. `anon_inode_init()` is an `fs_initcall`; its inode and
mount are still absent at this earlier call site. The instruction that
faulted increments the null inode's reference count. Reaching descriptor
creation alone does not measure the earlier JIT's output or execution.

The follow-up control calls the existing verifier/JIT path directly and
retains the program only in its native test driver, with a separate late
descriptor-publication control. In KVM, all five stages admitted two
instructions, emitted 27 JIT bytes and returned 74565; all five invalid-pointer
controls returned `-EACCES`. The earliest tested point was before
`workqueue_init()`, with one CPU online and interrupts enabled. Late descriptor
publication and close succeeded. Raw evidence is
`results/px3-bootstrap-loader-20261010-02/`. The measured limits are in
[the prototype README](../../experiments/proto/bootstrap-loader-stages/README.md).

What this teaches: the public loader wrapper's prerequisite closure includes
its publication mechanism. Its earliest usable point need not be the earliest
point at which core verification and executable-code publication work.
Calling core APIs directly avoids the descriptor dependency but leaves the
test driver responsible for program setup and lifetime; it is a diagnostic,
not a general loader or evidence of a compiled verifier. Moving boot services
earlier would change the native boot setup and is not tested here.

The bootstrap contract remains in [design.md](../design.md), P1/P8. No
verifier rule, admission budget or product path was changed. See also
[the pre-admitted-code distinction](bootstrap-code-and-loader-dependencies.md).
