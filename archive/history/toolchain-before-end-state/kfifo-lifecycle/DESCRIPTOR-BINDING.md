# Generated ephemeral kfifo descriptor binding

This experiment asks whether the stack descriptor used by unchanged Linux
`__kfifo_init`, `__kfifo_in` and `__kfifo_out` can be reconstructed from
persistent map state without writing its scalar field assignments by hand.
`generate.py` reads `struct __kfifo` and `struct state_value` from an
existing BPF object's DWARF. It binds matching `u32` fields by name, accepts
explicit scalar mappings for renamed fields, and requires an explicit
relation for the descriptor's `void *data` field.
It emits a C header that binds an ephemeral descriptor before a method call
and copies scalar fields back afterward. The map never stores the pointer.

The generator rejects an omitted pointer relation. The supplied relation
is an ownership assertion, not something DWARF proves. A type-compatible
but wrong relation is tested separately against the guest's byte oracle.

```sh
sh archive/experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-data-<run> results/kfifo-lifecycle-persistent16migratelayout-20261003 data
sh archive/experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-source-<run> results/kfifo-lifecycle-persistent16migratelayout-20261003 source
sh archive/experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-data-<run> results/kfifo-lifecycle-persistent16migratelayout-20261003 data x86
sh archive/experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v2-data-<run> results/kfifo-lifecycle-persistent16migratelayout-20261003 data x86 v2
sh archive/experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v3-correct-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v3 correct
sh archive/experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v3-swapped-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v3 swapped
sh archive/experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v3-multi-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v3 correct multi
sh archive/experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v3-alias-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v3 correct alias
sh archive/experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v4-short-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v4 correct single
sh archive/experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v3-capacity-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v3 correct single checked
sh archive/experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v5-wide-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v5 correct single checked32
sh archive/experiments/kfifo-descriptor-binding/run-kvm.sh .build/kernel-x86_64 results/kfifo-binding-x86-v6-wide-short-<run> results/kfifo-lifecycle-persistent16migraterename-20261003 data x86 v6 correct single checked
```

The third argument supplies previously recorded Clang-derived method IR,
the LLVM lowering pass and an object with DWARF. The script records that
source, compiles a new wrapper and BPF object, then re-extracts the layout
from the new object to check that the descriptor ABI has not drifted.
The guest loader is copied from commit `59f89c7`; all KVM console output,
IR, generated plans, object hashes and compiler output stay in the ignored
`results/` directories.

In `results/kfifo-binding-data-20261002/`, the generated `data→data`
binding passed the stock verifier and executed eight calls with six direct
map checks in four-vCPU KVM. The same source methods handled state across
calls and unsigned counter wraparound. In
`results/kfifo-binding-source-20261002/`, the deliberately wrong
`data→source` binding also loaded but the first write left the real FIFO
data byte at zero; the oracle expected three and stopped the sequence.
The missing-binding rejection is recorded in
`results/kfifo-binding-missing-20261002.log`.

The optional fifth argument `x86` takes the descriptor layout from the
saved **original Linux C** Clang Kbuild IR instead of the BPF wrapper
object. `llc-19` creates an x86 object with DWARF from that IR; the state
layout still comes from the BPF object. The source closure records Clang
18.1.3, while this experiment uses LLVM 19.1.1 for object generation and
BPF lowering. The generator normalizes x86's `unsigned int` and the BPF
wrapper's `u32` spelling. The cross-source plan matched the BPF-only plan;
`results/kfifo-binding-x86-data-20261002/` passed eight calls and six map
checks in KVM. The wrong `data→source` relation again failed the byte oracle
in `results/kfifo-binding-x86-source-20261002/`. The x86 object supplies
layout evidence only; it is not the code executed in the guest.

The optional sixth argument selects the map state layout. With `v2`, a
new leading field moves `state_value.data` from offset 16 to 20 while the
original x86 `__kfifo.data` remains at offset 16. The generated plan in
`results/kfifo-binding-x86-v2-data-20261002/` records that distinction.
The v2 wrapper passed eight calls and six map checks in KVM. Binding the
pointer to `source` instead failed the first byte check in
`results/kfifo-binding-x86-v2-source-20261002/`; the v1 control passed
again at `results/kfifo-binding-x86-data-postv2-20261002/`. This tests
layout-independent source generation for these two simple state versions,
with the pointer relationship still supplied explicitly.

The `v3` state renames `in` to `produced` and `out` to `consumed` and
reorders them. The seventh argument selects explicit scalar mappings.
`results/kfifo-binding-x86-v3-correct-20261002/` records
`in→produced, out→consumed`: the newly generated wrapper passed eight calls
and six direct map checks in KVM. The same layout with the two mappings
swapped also loaded through the stock verifier, but the guest detected
`expected_in=1 actual_in=0 expected_out=0 actual_out=1` after the first
write in `results/kfifo-binding-x86-v3-swapped-20261002/`. Omitting the
scalar mapping was rejected during generation (raw failure in
`results/kfifo-binding-x86-v3-correct-20261002/missing-scalar.log`). The
v2 positive control passed again at
`results/kfifo-binding-x86-v2-regression-20261002/`.

The eighth argument tests map object identity. With `multi`, the same
source methods operate on two map values selected by a request slot.
`results/kfifo-binding-x86-v3-multi-20261002/` passed six interleaved
calls and ten direct state checks in KVM; each slot retained its own data
and counters. With `alias`, both requests deliberately select key zero.
The stock verifier still loaded the program, but the guest found slot one
uninitialized (`mask=0`, `esize=0`, `generation=0`) after its init request
in `results/kfifo-binding-x86-v3-alias-20261002b/`. The single-instance
control passed again in
`results/kfifo-binding-x86-v3-single-regression-20261002/`. The slot-to-key
relation is hand specified in this experiment; DWARF does not infer object
identity.

The `v4` layout has only `data[8]` followed immediately by `guard[8]`,
while initialization still advertises a 16-byte FIFO. The generator's
current pointer check accepts any nonempty byte array. In
`results/kfifo-binding-x86-v4-short-20261002/`, the generated program
loaded through the stock verifier; after nine one-byte writes, the guest
found `guard[0]=3`. The write stayed within the map value but crossed the
field boundary. The original 16-byte layout passed again in
`results/kfifo-binding-x86-v3-postshort-20261002/`. A complete binding
algorithm therefore needs an explicit capacity relation between the FIFO
descriptor and its target byte array; DWARF layout and verifier acceptance
alone do not establish that relation.

The ninth argument `checked` supplies the explicit relation
`--capacity data=16` to the experimental generator. Its plan records the
required capacity and DWARF array length. The 16-byte target passed the
same eight-call KVM sequence in
`results/kfifo-binding-x86-v3-capacity-20261002/`. Applying that relation
to the saved 8-byte target was rejected before code generation with
`required 16 bytes, found 8` in
`results/kfifo-binding-x86-v4-short-20261002/capacity-reject.log`.
This check proves only that the declared static array is long enough for
the supplied capacity; the capacity assertion itself still comes from
outside DWARF and must agree with the actual FIFO configuration.

The two-byte-element variants make the capacity unit explicit. Original
Linux `__kfifo_init` takes its `size` argument in **bytes** and divides it
by `esize` before setting the element mask. An initial experimental call
with `(size=16, esize=2)` returned mask 7, not 15
(`results/kfifo-binding-x86-v5-wide-20261002/`); the corrected probe passes
`(size=32, esize=2)`. With `data[32]`, the generated binding passed 19
calls and 13 direct map checks in KVM, including nine two-byte writes and
reads (`results/kfifo-binding-x86-v5-wide3-20261002/`). With `data[16]`
followed by `guard[16]`, the weaker declaration `--capacity data=16`
passed generation and stock-verifier loading, but the ninth write set
`guard[0]=19` (`results/kfifo-binding-x86-v6-wide-short-20261002/`).
Declaring the actual 32-byte requirement instead rejected this target
before code generation (`capacity-reject.log` in that directory). The
original one-byte positive control passed again at
`results/kfifo-binding-x86-v3-postwide-20261002/`. This bounds the
capacity check to the real byte contract; it still relies on supplying
that contract accurately.

This establishes code generation for one ephemeral descriptor from flat
state plus an explicit pointer relation. It does not infer ownership,
infer or verify pointer, scalar, capacity or object-identity relations, support stored pointers,
handle variable length methods, or establish automatic complete-object
takeover. Arena
compat isolation is not involved.
