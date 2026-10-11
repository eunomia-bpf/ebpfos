# Bound function inputs

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Substitute bound source function addresses at direct calls, retaining the source body and original interface | WK pending; `int3_update`'s scoped argument-count compilation failure removed | Separate native/eBPF KVM guests: 8,192 pairs, zero differences across six words |

WK `052645` lists 77 argument-ABI failures. The tracing caller passes
`verify_insn` to three `uprobe_write` calls. Substituting that actual callback
and the existing scalar constants removes their register overflow; the
candidate emits a 256,544-byte object under the same seven WK lowering stages.
The scoped input retains three real source definitions and the callback's
original static binding. Callee compilation and admission remain required;
this check neither loads Linux source units nor runs an owner batch.

The reused memory control keeps both callback implementations, aliased cells
and all six observations. Stock Linux #108 independently verifies five
exports (298 processed instructions); native Linux boots separately.
LLVM 18.1.3 and verifier limits are unchanged. Host controls cover local/global
symbols and weak, preemptable, missing-body and dynamic exclusions.

Three failed host attempts retain an earlier Clang callback specialization,
an unsupported option, and the same specialization at O1. The corrected host
input preserves the callback parameter with the observed Clang option;
canonical Linux inputs and product flags stay unchanged.

[Key data](FUNCTION-ADDRESS-ABI-20261011.csv) and
[paired observations](FUNCTION-ADDRESS-ABI-20261011.cases.csv) cite
`results/v-function-address-arguments-20261011/`, compressed as its adjacent
`.tar.gz`: source/tool snapshots, scoped compilation, tested inputs,
executed artifacts, recipes and guest logs. Canonical IR/BTF/images remain
references. Pointer-provenance work remains held for U's field/phase evidence;
the new rule's whole-image admission count awaits WK.
