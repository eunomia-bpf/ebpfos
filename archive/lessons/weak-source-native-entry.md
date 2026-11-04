# A weak source body is not the winning native entry

The [weak-source audit/CSV](../../experiments/v-linking/weak-source-20261025/analysis.md) finds six weak definitions in Linux's trampoline object that the reader incorrectly assigns to x86's winning native entries. An ELF spelling does not establish that this source definition survived linking. The reader now preserves distinct declarations for weak definitions and known mismatched external definitions, and refuses missing weak provenance. All six winning source units remain preparable. Census-input replay loses zero frozen names; weak-input replay withdraws the incorrect `arch_protect_bpf_trampoline` selection from both lists, with every loss named. Fifty-three controls and the unchanged-image five-generation KVM regression pass; no new original is counted as executed.

The [October26 V discarded-owner readback/CSVs](../../experiments/v-linking/f1-weak-owners-20261026/analysis.md) distinguishes a weak body's missing owner from an unknown live body. The narrow case requires an actual pre-optimization WeakAny definition without address-taking, no outgoing inline path, a different strong definition in the merged source IR, and the winning declaration under that name in the final ELF. The reader excludes fifty-seven such dead owners without assigning their inlined code to the winner; forty other missing owners remain unresolved. Thirty-nine controls include a real strong-over-weak LTO image, an address-taken refusal and a missing-native-winner refusal. Three complete historical selections return against the previously executed KVM journal, with no frozen losses or new execution claim. The fourth recovered source plan, sys_ni_syscall, still lacks typed alias coverage and remains unsupported.

A3 later found the same ownership problem in a non-weak inline fallback. The
census's `bpf_prog_test_run_syscall` comes from `include/linux/bpf.h` and
returns `-524`; the producer's implementation comes from `kernel/bpf/syscall.c`
and actually runs the program and copies its result. Its native USER_PTR_MAX
patch therefore has no corresponding bound capture in that census body. The
existing link check stopped the replacement (`results/aotall-a3/post-export.log`).
The intermediate image keeps the complete native function and records the
[refusal](../../experiments/aot/a3/runtime-capture-refusals.csv); the strict link
check remains. A matching name and prototype do not make a header fallback
the current implementation. The current definition still needs compilation.
