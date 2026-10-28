# Protocol loops

The shared kernel implements the generic contract in `kernel/bpf/check_btf.c`
and its state comparison in `kernel/bpf/states.c` (kernel commit
`12248cc4ea5b90b25f4dfaf864723b3d8804b964`). The source selector remains optional
in `scope/loops.cpp`; the [class comparison and CSVs](../../../../experiments/u-verifier/protocol-rule-20261028/analysis.md)
retain the measured gains and remaining preparation/comparison failures.
The retired standalone patch remains available in Git history.

The contract, state-comparison preconditions and conditional safety argument
are in [the protocol-loop note](../../../../docs/idioms/protocol-loops.md).
The ordinary state comparison runs before inspection of iterator stack slots.

The fixtures cover a concurrent flag loop, balanced references, an unannotated
loop, out-of-bounds reads including a value changed inside a loop, a reference
leak, ordinary finite programs, invalid contracts and missing administrative
authority. Only expected safe admissions execute. `observe.h` supplies the
same source loop to BPF and a separate native diagnostic. The updater belongs
to the test driver and runs on a different CPU before BPF starts.

Build paired images from the same source/configuration and budgets, with
only the generic rule added to the candidate, and retain them as `baseline.bzImage` and
`candidate.bzImage`. Then run:

```sh
make kvm-test KERNEL_IMAGE=/workspaces/prepared/bzImage GUEST_CONFIG=/workspaces/prepared/protocol_loops.json
```

The shared guest configuration supplies this case's prepared inputs:

```json
{
  "tools/componentizer/tests/protocol_loops": ["--work", "/var/tmp/protocol-loop-controls", "--images", "/workspaces/prepared/protocol-images"]
}
```

The command uses `tools/kvm_guest/__init__.py` with real KVM. It retains commands,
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
