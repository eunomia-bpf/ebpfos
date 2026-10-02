# x86 bit scan lowering feasibility

This is an isolated compiler experiment on the unchanged Linux
`kernel/lib/kfifo.c` closure for `__kfifo_init`. The x86 Kbuild front end
encodes `fls_long` as a `bsrq` inline assembly call. The LLVM BPF backend
cannot assemble that x86 instruction.

`lower_bsr.py` recognizes exactly the observed 64-bit `bsrq` call with a
register initialized to `-1` and replaces it with `63 - ctlz(x)` in a copy
of the LLVM IR. The nonzero operand behavior is equivalent. The zero case
is outside the original IR's defined range at the following `zext nneg`,
so this experiment makes no claim about zero input behavior. The script
requires exactly one match and retains the full IR diff.

```sh
sh experiments/kfifo-bsr-lowering/run.sh .build/m3-nullblk-x86_64 results/kfifo-bsr-<run>
```

This checks target code generation only. It does not load a BPF program,
reach the verifier, or claim a working `__kfifo_init` method. Even if the
backend emits an object, storing its `data` pointer in state remains a
separate verifier and ownership problem. The literal IR substitution is a
feasibility probe, not a componentizer implementation.

On 2026-10-01, the raw output in `results/kfifo-bsr-20261001/` showed the
original IR failing BPF code generation with LLVM 18.1.3 and 19.1.1. After
the `ctlz` substitution, LLVM 18.1.3 still failed with an unimplemented
opcode, while LLVM 19.1.1 emitted a BPF object. Thus this experiment
identifies a compiler-version dependency for this particular generic
bit-scan lowering; it does not establish verifier admission or execution.

## Native semantic differential

`run-native-kvm.sh` emits x86 objects from the original and transformed
`__kfifo_init` IR, removes unrelated Linux export metadata for linking, and
compares return values and all FIFO fields in one guest process. Its 512
deterministic cases vary element size and positive element count, including
non-power-of-two counts and the size-one error case. Zero element count is
excluded because the original optimized IR marks the subsequent bit-scan
result nonnegative, so this experiment cannot claim defined zero-input
equivalence.

```sh
sh experiments/kfifo-bsr-lowering/run-native-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-bsr-native-<run>
```

The four-vCPU KVM result in `results/kfifo-bsr-native-diff-20261002/`
reported `KFIFO_BSR_NATIVE_DIFF_PASS cases=512`. This supports the
`bsrq`-to-`ctlz` lowering on the tested nonzero domain. It is still an x86
guest user-space differential, not BPF verifier admission or a source
`__kfifo_init` component execution.
