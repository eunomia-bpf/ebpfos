# Protocol loops

`verifier.patch` is an experimental generic rule against kernel commit
`973cde00bcc0432a6754c41b9aa6c5e178bcf8a1`. It is not installed in the shared
kernel. Whole-image gain and automatic source-contract selection remain open.

A privileged program can declare the BTF function tag
`loop:kernel_protocol`. At an active loop state, the rule uses the existing
`states_equal(..., RANGE_WITHIN)` comparison and existing SCC backedge
propagation. It removes the termination obligation only. It changes neither
instruction limits nor pointer, stack, reference, locking or context checks.
The tag is a progress assumption supplied at load time; it does not establish
that an arbitrary changed loop follows the original Linux protocol. The
differential effects check remains independent.

The fixtures cover a concurrent flag loop, balanced references, an unannotated
loop, out-of-bounds reads including a value changed inside a loop, a reference
leak, ordinary finite programs, invalid contracts and missing administrative
authority. Only expected safe admissions execute. `observe.h` supplies the
same source loop to BPF and a separate native diagnostic. The updater belongs
to the test driver and runs on a different CPU before BPF starts.

Build paired images from the same source/configuration, applying only the
patch to the candidate, and retain them as `baseline.bzImage` and
`candidate.bzImage`. Then run:

```sh
python3 tools/componentizer/tests/protocol_loops/run.py \
  --work /var/tmp/protocol-loop-controls \
  --out results/protocol-loop-controls --images results/paired-loop-images
```

The command uses `tools/kvm_guest.py` with real KVM. It retains commands,
complete verifier logs, load verdicts and execution results. An interrupted
arm can be rerun with `--arms candidate` and a new scratch directory after
preserving its failed artifacts. Fixture executable sections are compared
without rewriting instructions. These are bounded synthetic controls, not a
whole-image result or a proof of verifier soundness or Linux equivalence.

`--scope-tool /var/tmp/scope-loops` exercises the source contract emitter
instead of hand-written C tags on the five loop cases. The runner passes
each unmodified fixture as its own native-original input, compares executable
sections before and after tagging, and retains the emitted LLVM/BTF objects.
Explicit finite/invalid contract fixtures still test the kernel interface.
