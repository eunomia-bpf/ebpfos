# Container-of through complete callers, 2026-10-07

Two real `2d3e88d9f` BusyBox-cohort callbacks compile with their whole
source closures, pass the stock verifier, and run in four-vCPU KVM.
Separate native and eBPF guests match **2,048 cases and full-width serialized
post-states, zero differences**. No source function or callee is rewritten.

| Source root | Closure bodies | Enclosing object / member offset | Cases | Admitted | Running |
| --- | ---: | --- | ---: | ---: | ---: |
| `free_vmap_area_rb_augment_cb_rotate` | 1 | `vmap_area.rb_node`, 16 bytes | 1,024 | 1 | 1 |
| `__anon_vma_interval_tree_augment_rotate` | 1 | `anon_vma_chain.rb`, 32 bytes | 1,024 | 1 | 1 |

Both callbacks come from Linux's augmented-rbtree macros. The first copies
the old subtree size into the new node and recomputes the old node's maximum
from its interval and children. The second similarly updates an interval
endpoint aggregate, reading the old chain's VMA. All original direct callees
are already inlined in the canonical IR; these are actual singleton source
closures, not cuts with stubbed callees.

## Verifier-native form and its soundness

A compiled constructor creates the entire enclosing object. Its member
pointer is a borrow of that known region; direct BPF calls retain the
region, offset and lifetime in caller context. The source still computes
`container = member - offsetof(T, member)`. The original IR's **-16 and
-32 byte GEPs remain**. The stock verifier can follow them because they
stay inside the actual enclosing allocation supplied by the complete caller.
It also follows the child-node pointers stored in the caller's stack.

BTF supplies the exact embedding and layout. It does not manufacture
allocation or lifetime. These pilots need no readonly-cast helper: they
retain region provenance from construction through the callback. An entry
receiving a scalar address, a pointer to an independent member allocation,
or a pointer without enclosing extent is outside this form. General
`PTR_TO_BTF_ID` casts and owner allocation/RCU contracts remain open.

The source writes exactly two aggregate fields. Complete source storage is
private to the test invocation, and its lifetime includes both the callback
and post-state inspection. The callbacks' reads and writes retain their
source addresses, widths, order and unsigned comparisons. There is no list
sentinel conversion, escaped view, runtime validation for admission or
external native dependency. This does not establish general tree iteration,
concurrent reclamation, arbitrary shared-field authority or MM ownership.

## Inputs and state comparison

libbpf dumps layouts from the canonical image's BTF: `vmap_area` 72 bytes,
`anon_vma_chain` 64 and `vm_area_struct` 192. The test closure has no
constructor exports, so the eBPF fixture driver constructs complete old,
new, left and right records itself. VMA profiles are full readonly fixture
objects in the BPF object's data; native profiles have matching layouts.
No guest-native MM object enters the eBPF program.

The cases cover all four combinations of nullable left/right children and
four magnitude profiles, including the high unsigned bit and all bits set.
The anon-chain cases also vary page offsets and VMA interval length. The
constructor initializes the old aggregate before the callback and supplies
distinct old/new nodes. These are synthetic metadata fixtures; boundary
integer patterns need not describe a reachable live kernel address range.
Parent/color topology, allocation, anon ownership and complete tree
rebalancing are outside the tested contract.

After each callback, the driver serializes every word of the four enclosing
records. Scalar words keep all 64 bits; pointer words compare expected
fixture identity instead of unrelated cross-guest numerical addresses.
All pointer identities remain unchanged. The anon-chain row additionally
includes its VMA start, end and page offset. Forty output words are compared
per case, with zero padding for unused slots. No digest or 32-bit return
stands in for these values.

The syscall test-run interface copies its input context back to userspace;
the driver uses that test interface to return the serialized state. This is
test output, not per-call copying of component-owned data or staged
writeback. `CASE` rows identify calls; `STATE` rows identify their complete
outputs. The report checks both sequences, every expected `(function, seed)`
exactly once, and forty complete words per state. Replaying missing or
duplicate state rows fails the comparison.

The old/new aggregates differ after the callback in **244 vmap cases and
334 anon-chain cases**. Both guests agree on those results and all other
serialized words. Thus the result is not merely repeated success from a
void callback or unchanged fixtures.

## Actual compilation and guests

The same original-IR C++/libbpf pipeline as the
[list](TYPE-CLOSURE-LISTS.md) and [integer-union](TYPE-CLOSURE-UNIONS.md)
pilots extracts the complete source definitions and links the fixture driver.
`--retain-members` keeps both real roots as direct BPF subprograms in both
test arms. The final program contains five subprograms: entry, two fixture
constructors and two Linux callbacks. LLVM MC lifts no source instructions
here; the source closures contain no assembly or unresolved call.

The stock verifier processes **1,512 instructions** against its unchanged
1,000,000 limit, maximum three states per instruction, 95 total and peak
states. JIT output is **2,898 bytes over five subprograms**. Both guests have
four vCPUs and 3,072 MiB and report status zero before host termination.
The verifier and its limits are unchanged.

Source is Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3,
from `/workspaces/canonical/20261006-2d3e88d9f/`. Execution uses the identified
`7.1.8-00303-g48cdc9785170` test image, as in the earlier pilots, with GCC
13.3.0 / GNU ld 2.42. Its old project options are unused: these are ordinary
syscall programs, without project flags, imports or function substitution.
The native oracle runs the original x86 Linux closure linked with identical
fixtures as a process in the separate guest. This is a source-closure
differential test, not a live MM subsystem or all-eBPF boot.

## Evidence and reproduction

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --fixture containers --retain-members \
  --results results/v-container-source-closures-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

Raw: `results/v-container-source-closures-2d3e88d-20261007.tar.gz`: original
and lowered IR, complete source/final graphs, fixture types, source/tool
snapshots, object/disassembly, commands, both full KVM logs, stock verifier
output, per-function outcomes and post-state checks. Object SHA256:
`2ac1d9f1eddcbe206deecd0c0f99eabd3cceb3ffec92a522a1b56cbab012a1ab`.
Test-image bytes and release verifier source are retained in the earlier
list archive; the new archive records matching identities/configuration.
Finished archives are checked before expanded results are retired.
The source-closure archive has 52 checked payloads, 22,013,215 compressed
bytes, SHA256
`3a19fd3254e51280de3d06dc9dc1bece09b71087d218e3243ab4e483664fbe9b`.

The exact object also passes fresh stock admission on the canonical image
in four-vCPU KVM. All five BTF bodies, including both Linux callbacks, are
recorded there. M2's source/final graph and loaded-object join succeeds.
Admission-only raw evidence is
`results/v-container-canonical-admission-2d3e88d-20261007.tar.gz`, 13 checked
payloads, 2,524,669 compressed bytes, SHA256
`70c8d37bbc4e1310f9d64a530b8c393c5bca0064d73537825a06d66fd20b5f3d`.
The canonical image does not support syscall test-run; paired execution
uses the separately identified test image. Both results and caller limits
are supplied in [`type-closure-outcomes.json`](type-closure-outcomes.json).

**End counts: 2 compiled / 2 accepted / 2 running; classes (a)/(b)/(c)
0/0/0; 2,048 cases / 2,048 post-states / zero differences.** Across the
lane's three selections there are six distinct accepted/running roots.
The demonstrated container form preserves a known enclosing allocation
through a complete caller; it is not a general BTF trust-producing cast.
