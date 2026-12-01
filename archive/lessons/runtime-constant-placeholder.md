# A boot-patched immediate is not its assembly placeholder

C5 now gives the original boot initializer a native capture cell for each recognized group, while retaining its original instruction patches. Only groups whose patch writers are all recognized get read-only-after-init storage. The compiler imports that actual allocation instead of substituting a live read of the mutable source variable. Native readers retain their MOV/SHR instructions; the in-place KVM comparison changes the original variables after boot and checks both the frozen results and the changed source values. [Configuration and scope](../../experiments/p-compiler/c5/runtime-constants-config.json) retain the native image recipe and distinguish this fixture from whole-image admission. Images without such a provider keep the original immutability refusal.

The [October19 source-closure retry](../../experiments/v-verifier/TYPE-CLOSURE-USER-MEMORY-20261019.md)
finds an extraction precursor: runtime patch sections name storage absent
from LLVM operands. The MC dependency decoder now retains that source object
and its initializer dependencies without changing the instruction. The
repaired reader still refuses emission because `USER_PTR_MAX` is mutable BSS
initialized to zero and its boot capture is outside the selected closure.
Storage discovery supplies neither the frozen value nor user-memory access
authority; preserve that later refusal. Three positive, two unrelated-section
and two missing-storage controls pass, with no new original admission or
execution. The earlier boot-capture implementation remains distinct from
retaining its actual producer in a complete pilot.

WK's actual user-copy verifier trace loads `0x123456789abcdef` into R8 at instruction 13, then uses it in the source pointer clamp. This is the `runtime_const_ptr` placeholder, rather than the running kernel's captured `USER_PTR_MAX`. [Scoped result/CSV](../history/wk-runs/wk-hubs-20261012T135813951166Z.md), [workstream analysis/CSV](../../experiments/v-verifier/REGISTER-COPY-20261012.md); the actual P9 verifier payload is retained as `results/v-copy-roles-20261012/wk-user-verifier.gz`. The hub was not executed.

Linux patches the immediate using the `runtime_ptr_USER_PTR_MAX` relocation record after boot chooses its limit (`arch/x86/kernel/cpu/common.c`). The source variable is mutable; the instruction captures its value once. Reading that variable later is not equivalent. The existing MC runtime-constant decoder deliberately accepts global reads only for `.ro_after_init` variables and does not solve this case.

Decode the instruction and patch record together, and bind the captured value before using the clamp or enabling user-memory execution. A guessed architectural limit or a mutable-global substitution would change source semantics. This binding remains open; neither the directional type repair nor an admission verdict supplies it. [Design Compilation](../../docs/design.md) owns the instruction-semantic requirement.

The execution decoder now refuses reachable unbound patch sites from the MC PC-relative record, including linked groups merged into init data and selected alternative bytes. Ordinary immediates, other extents and unreachable/inactive sites remain supported; direction-only analysis supplies no execution binding. Sixteen host controls, including the original user-copy macro, pass. This is a correctness refusal, not an admission gain or a captured-cell implementation. The initial small-immediate test used a shorter `mov` encoding with an eight-byte patch field; forcing `movabsq` gives the intended record. Initial/final controls and complete compiler sources are compressed in `results/v-copy-roles-20261012/runtime-sites.tar.gz`, with the workstream CSV.

The [P capture repair/CSV](../../experiments/p-asm-files/runtime-capture-20261012.md)
replaces validated source boot-patch loops with per-group cell stores at their
original point. Exact MC immediate fields and pure runtime-const consumers
read that capture, retaining pointer types and byte truncation. Unconverted
writers keep the group unbound. Seven original groups bind; `_copy_from_user`
compiles again, with admission left to WK. The first private recapture test
matched 1,024 pairs but failed 512 independent expectations in each guest:
Clang had reused pure asm results across the test's second patch. Linux's
once-at-boot contract does not promise re-evaluation of those SSA results.
The corrected family captures fixed values before varying the source and
inputs, and also covers shared MC consumers and carry: 1,024 pairs match with
zero invariant failures. Raw `results/p-runtime-capture-20261012/` retains
both designs; the original boot and user-memory fault paths remain unexecuted.

The [161059Z BusyBox compilation readback/CSVs](../history/wk-runs/wk-busybox-open-scope-20261015T161059Z-compile/analysis.md) retains74 new storage-binding refusals. Actual `unbound_kernel_storage` records include generated runtime captures for USER_PTR_MAX in11 roots and d_hash_shift in4, alongside missing established bindings for real Linux objects. Preserve the refusal: a generated capture symbol does not prove its boot/runtime value or trusted backing. The named ranking is overlapping source-binding work, not proof of absent native symbols, new native-function candidates or a causal compiler commit. No compiler or KVM call is added by the saved-log readback.

The [word-capture binding comparison/CSVs](../archive/experiments/u-imports/runtime-word-storage-20261016/analysis.md) permits the producer's64-bit integer capture form under the same immutable native storage contract as pointers. Seven word PoCs gain; the pointer control and ten refusals stay. The complete25-root BusyBox capture group and10 scheduler remainder move24 capture checks from representation refusal to the unchanged boot-immutability refusal; all35 LLVM modules stay byte-identical, with0 storage-stage/admission gains or valid-binding losses. USER_PTR_MAX remains mutable BSS, so a live read cannot replace the frozen boot instruction. Byte shift captures and unnamed native lexical scopes remain unresolved. No original boot/entry execution was measured.

The configured AOT link exposed a second representation: a trusted JIT body can preserve the original MOV immediate and emit its native runtime patch table. The binder must accept that actual relocation record rather than demand a captured-cell read. Attribute records by function extents, retire the replaced native operand, and retain the emitted record. Source lowering must also retain the original boot patch loop for native-tagged capture groups, since native and raw JIT consumers still need it. The focused SECTION KVM test in `results/section/runtime-records-kvm/` patches the emitted init-section immediate through that original table and compares linked execution with native; unit controls cover pointer and shift groups, neighbouring functions and unchanged native preparation. Full-image boot remains a separate required check.
