# Actual callable linkage in BTF, 2026-10-06

`8de8e4de` repairs emitted BTF linkage in the product C++ LLVM finalizer.
The 6531 matching-image measurement remains **790 built / 22 accepted /
21 clean composed functions**. **No new function passes load or runs composed.**
The repair clears the first container-class failure in 73 targeted roots;
each reaches another stock rejection. First-failure classes (a)/(b)/(c) change
from **201/41/526** to **135/43/590**. These are diagnostic changes, not gains
in the execution metric.

## Compiler rule

LLVM internalization already makes source helpers internal, but their source
`DISubprogram` can still describe a global callable. LLVM then emits
`BTF_FUNC_GLOBAL`, and stock global-call checking converts an untagged struct
argument into a whole-record memory contract. For example,
`__x64_sys_arch_prctl` fails a 168-byte `pt_regs` argument check against its
first eight-byte member, before the function's body is checked.

The finalizer now makes the debug linkage agree with the existing LLVM
linkage. It preserves executable instructions, actual linkage, signatures,
source type nodes, compile units, annotations, SSA debug operands, inline
scopes, labels and cyclic loop locations. It handles both debug intrinsics
and LLVM 18 debug records, including assignment records and their locations.
Exports remain global; already internal source helpers emit static BTF and
retain the caller's actual pointer facts. The standalone ABI debug pass uses
the same implementation. No checker, limit, kernel code, pointer trust or
field permission changes.

## Measurement

This uses the latest completed **1,006-root 6531 cohort**, compiler baseline
`db39f5fc`, and durable runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
It differs from the coordinator's earlier 110 container / 67 scalar snapshot:
the completed baseline has **120 container / 76 scalar first failures**.
Stock Linux 7.1.8 and LLVM 18.1.3; image SHA-256:
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.

All 120 baseline container roots are freshly rebuilt from the protected source
units. The other 886 build outcomes are reused explicitly, including 670
verbatim recorded objects. Every one of the 790 built objects is loaded
afresh in KVM. There is no fresh full-cohort compilation or paired control
guest claim. Before the change, focused replays of
`__anon_vma_interval_tree_augment_rotate`, `__x64_sys_arch_prctl` and
`__legitimize_mnt` reproduce their recorded objects byte for byte. The candidate
recipe changes only the final subprogram plugin.

All **120 candidate executable sections are identical** to their recorded
objects; 42 entire objects are identical. All 78 changed load diagnostics are
within the targeted roots. Of those, 73 clear the container category:
36 reach native kfunc permissions, 28 end on a different instruction/diagnostic,
seven reach scalar dereferences, one reaches a bounds error and one a pointer
integer operation. Five change their diagnostic within the container category.
The target admits **0/120**, with classes **54/2/64**. The remaining 47 container
first failures include 22 record extent errors, 11 negative accesses and
14 variable offsets. Class names use the existing read-only decision-table
classifier; an instruction printed at the end is retained verbatim when the
checker gives no separate terminal reason.

The composed KVM run loads and binds 22, exercises and runs **21 clean
functions**, performs **4,957 compiled calls / zero fallbacks**, and produces
successful BusyBox output equal to native. Both guests complete
`F_GUEST_END`, exit zero and have no console recovery failures. They hold the
shared KVM lock and use four vCPUs / 2 GiB. Compiler concurrency is four;
this lane performs no kernel build or LTO link. The admitted providers use
unchanged recorded objects, so this execution is a regression check, not
credit for the linkage rule.

## Checks and remaining type loss

The host regression verifies both callable visibility directions, retained
source SSA descriptions, recursive local types and a local static, inlined
scopes, loop metadata, record-format debug locations, idempotence and unchanged
emitted executable bytes:

```
python3 tools/componentizer/test_abi_debug.py \
  --plugin .build/v-container-6531/abi-debug.so \
  --abi-plugin .build/v-container-6531/compiler/abi.so \
  --subprogram-plugin .build/v-container-6531/subprograms.so
```

Read-only instruction audits cover **790 objects / 2,639 functions /
790 published exits / 50 KOperation sidecars**, with zero indirect-call
forms, reserved-register operands or invalid terminals. The private terminal
in `__get_user_pages` calls actual native FUNC ID **33152**,
`bpf_ebpfos_effect_fatal_bug`, registered with flags **131072 (`KF_NORETURN`)**.
The audit reads sorted BTF-ID/flag pairs, avoiding the stale function-label
lookup corrected in [the native-result report](KOPERATION-RESULT-TYPES.md).
The earlier original 30-form repairs remain at their LLVM origins; see
[the ABI/form report](ABI-TYPE-PROPAGATION.md). No post-codegen exit is added.

LLVM API inspection of two residual container cases finds another actual
information loss: the source describes `anon_vma_chain` and `mount` enclosing
records, but the full-graph matcher returns no type because nested source
graphs are incomplete. Matching complete outer records while permitting
their nested forward declarations succeeds for both. The `anon_vma_chain`
conversion retains only `rb_node` with offset -32. The `mount` view shares
the original `vfsmount` SSA value, but its debug expression carries offset
-32; the earlier zero-offset description omitted that expression. This
correction leaves the measured counts unchanged. This is a diagnosis, not a
landed enclosing-pointer recovery or a new permission. The original null
tests and failing accesses remain intact. Scalar first failures now total 83.

Raw evidence: `results/v-container-6531-20261006.tar.gz`, containing the
protected compiler, original object archive, 120 candidate objects, entry
reports, recipes, comparisons, compiler logs, wire/decoded stock and composed
guests, native flags and read-only form audits. Only four cited diagnostic IR
samples are kept: `probe/11845-8.bc`, `probe/13687-8.bc`,
`probe/1320-12.bc`, and its finalized counterpart. The focused finalized object
matches the measured candidate object exactly. No deleted Python generator
is restored or called; retained Python only orchestrates or reads evidence.
The [complete table](btf-callable-linkage-6531-20261006.tsv) labels all reused
and fresh outcomes.

**End counts: 22 accepted / 790 built; classes 135/43/590;
21 clean composed; V admission/composed gain 0.**
