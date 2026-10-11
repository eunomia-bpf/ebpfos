# Memory call arguments

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Inline complete small bound helpers whose five memory pointers plus scalar inputs exceed the BPF call registers | WK pending; two scoped sysctl caller compilation failures removed | Separate native/eBPF KVM guests: 8,192 pairs, zero differences |

With WK `020934`'s frozen lowering, `__register_sysctl_table` and
`insert_header` change from argument-count errors to 597/352 BPF slots.
Three real `init_header` calls are inlined. Its original definition/interface,
source write declarations and remaining caller dependencies are retained;
Linux admission and closure credit await WK. No new pointer/write contract,
per-CPU change or verifier limit change is included.

The generic control configures and observes five cells through its exports,
exercising aliased pointers, dynamic scalar inputs and volatile updates.
All six output words match. Stock Linux #108 independently verifies the three
ordinary exports; LLVM 18.1.3 emits the program. Eligibility, source-effect,
repeat-preparation, aggregate-return and constant-pointer host checks pass.
The first loaded attempt expected an encoded BTF name and executed zero BPF
cases. The corrected run and the final compiler rebuild's repeated comparison
are retained. `is_x86_event` remains held for checked field/phase evidence.

[Key data](MEMORY-CALL-ABI-20261011.csv) and
[all final paired observations](MEMORY-CALL-ABI-20261011.cases.csv) cite
`results/v-memory-call-abi-20261011/`, compressed as the adjacent `.tar.gz`:
compiler sources/build commands, coherent selected inputs, baseline/candidate
lowering, executed artifacts, both guest logs and verifier output.
Canonical IR/BTF/images are referenced in place.
