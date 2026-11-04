# LLVM/ELF scalar leaf certificates

The shared effects tool can emit a Lean proof from a whole LLVM definition and
its exact ELF function extent. The supported class is an i64 constant-return
leaf, compiled to a nonnegative MOV64-immediate or a zero-extending MOV32,
followed by EXIT. Debug intrinsics have no executable effect; other source
instructions are refused. Lean checks the instruction fields and immediate
against the source result. Extra instructions, memory effects, calls, wrong
results and unsupported immediate encodings do not acquire a certificate.

This is functional translation validation for a restricted class, not another
kernel safety verifier. Normal eBPF admission still runs the upstream verifier.
Neither the exporter nor Lean inserts any instruction or check in a call.
The LLVM parser/object reader and source frontend remain trusted extraction
interfaces; the proof models the eBPF ISA fragment, not x86 JIT correctness.

For a prepared IR and object, run:

```sh
python3 -m verifier.tools.componentizer.effects.scalar \
  --ir /workspaces/formal-inputs/scalar/old.ll \
  --object /workspaces/formal-inputs/scalar/old.o \
  --function __x64_sys_getpgid --namespace PgidOld \
  --project formal --output /workspaces/formal-inputs/scalar/PgidOld.lean
```

The command invokes the shared C++ LLVM tool, writes proof data, and runs Lean
before returning success. It does not publish an entry. Deployment follows
only after this succeeds. Retain the prepared objects for the subsequent loader.

The instance sources are `runtime/tests/scalar_leaf.bpf.c` and
`scalar_leaf_entry.bpf.c`. Compile the leaves and load anchors separately with
Clang, combine their IR with `llvm-link`, and use `llc` for ordinary BPF emission.
This keeps native-callable functions as verified global subprograms, named as
the original Linux entries. The anchors package them for verifier admission;
entry linking calls the selected global function directly, not its anchor.
No extra wrapper call runs on the Linux path.

`formal/Instances/EBPFOS/Generated/` holds the checked data for both versions'
two entries. The general theorems are in `Scalar.lean`, `Leaf.lean` and
`Entry.lean`. The former separate-cgroup entry publisher is retired. Scoped
publication uses the shared kernel-rule path; its existing KVM controls live
in `runtime/tests/test_kernel_rule_kvm.py`. The running kernel and its JIT,
syscall boundary selection, binding ABI and retirement mechanisms remain
trusted platform and cold-lifecycle contracts. The instance is not a proof of arbitrary Linux code,
full LLVM transformations, the entire verifier, or the Linux memory model.

The same command also accepts `--kind field` for one aligned original i32
load/return (optionally zero-extended to i64), and `--kind store` for a void
function storing its i32 second argument to one field of its original first
pointer. Both classes use the LLVM data layout and constant argument-derived
GEP offset, and validate the complete ELF function extent in Lean. Other source
instructions, volatile/atomic operations, wrong fields, changed stored values
and lost second source stores receive no certificate. Field argument lifetime
and source authority remain original caller contracts; the exporter adds no
runtime guard. The store instance is in `FieldWriter.lean`/`FieldStores.lean`;
the common native/BPF C bodies are in `formal/Instances/Examples/field_readers.c`.
