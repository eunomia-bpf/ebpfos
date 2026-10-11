# Bound direct calls with retained interfaces

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Inline eligible direct calls to small, bound bodies with too many memory arguments; preserve exported definitions, prototypes and other users. Keep the 128-instruction limit; remove the separate 16-block cutoff. | Pending WK's next full run. Scoped compilation recovers `__register_sysctl_table` and `insert_header`; no loads claimed. | 8,192 separate native/eBPF KVM pairs, zero differences across five cell words and the returned scalar; three named globals verified, 158 instructions processed. |

Both sysctl baselines fail argument-count code generation and both candidates emit objects. Inputs preserve `init_header`'s actual 140-entry source writer table, `__ebpfos_field_writers.2882`, and copied write declarations. Sixteen host controls preserve interfaces, binding-labelled calls and existing exclusions. No pointer/write contract, per-CPU lowering or verifier limit changes. The previous [bound-call readback](BOUND-CALL-READBACK-20261011.md) omitted that writer table: `llvm.compiler.used` alone did not reproduce the production failure.

Huffman inlines its 20-block helper but still fails at `HUF_readStats_body_bmi2`; xattr reaches an unresolved indirect call. Neither gains compilation/admission; earlier fwnode probes also gain nothing. Pointer losses stay held for U; [implementation](../../docs/implementation.md) records earlier V regression recoveries.

The existing `memory_call_arguments.c` control executes the original helper on separate native Linux and its complete inlined effects on eBPF. Final-rule ELF equals the executed ELF byte-for-byte (`bca78f0bd598d723955af8b742cd9de2bef4d7f1ece65e471acc9c5a8a38bb79`). LLVM 18.1.3; stock BPF Linux 7.1.8 #108, unchanged limits. Raw retains two corrected setup failures: unreachable wide-helper code generation, then a wrong verifier-entry name with zero BPF cases executed.

[Key CSV](DIRECT-CALL-EXPORTS-20261011.csv), [8,192 case rows](DIRECT-CALL-EXPORTS-20261011.cases.csv): raw `results/v-memory-call-blocks-20261011/`, compressed as `results/v-memory-call-blocks-20261011.tar.gz`. Includes scoped commands/logs, final host controls, frozen compiler/plugins, executed artifacts, guest/verifier logs and artifact equality. Canonical IR/BTF/images referenced in place. Targets come from WK `052645Z`'s function table and argument-ABI cluster; WK alone measures full admission/closure deltas.
