# The scalar diagnostic excluded original narrow arguments

The differential driver accepted only i32/i64 arguments, although its request-word conversion already used `CreateZExtOrTrunc` to the original argument type. Testing the original `bpf_opcode_in_insntable` (i8 argument) exited with status 2 before either guest ran. Accepting integer widths 1–64 lets that existing conversion exercise the source ABI.

The repaired driver ran 4,096 inputs in separate native/BPF KVM guests, covering all 256 byte values. All six observed words matched; the original global function was independently accepted, with six body slots and twelve processed verifier instructions. Limits were unchanged.

This also disproved an expected new admission: WK's older table marked this function as an unbounded-offset failure, but the current baseline already admitted it after the scalar-extension repair. A dense homogeneous storage-view candidate removed its table load and passed 1,112 host pairs; it was withheld because it added no admission for this target. The candidate was not executed in KVM.

Evidence: [raw archive](../../results/v-selected-tables-20261010.tar.gz), `summary.json`, `differential/commands.json` (initial driver failure), `differential-baseline/{comparison.json,stock-verifier.log,native-kvm.log,bpf-kvm.log}`, and `candidate.patch` / `views/summary.json`. The compiler candidate remains a diagnostic; the committed change is the driver width filter. See [zero-gain probes](zero-gain-probes.md) for the existing rule against treating such probes as cluster repair.
