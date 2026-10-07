# Event bitfield reader closures, 2026-10-07

`rb_event_length` and `ring_buffer_event_length` compile with their complete
two-body Linux source closure, pass stock admission and run in separate
four-vCPU KVM tests: **2 admitted / 2 running, 16,384 paired cases, zero
differences**. The native oracle runs the original x86 source bodies in a
separate guest with identical fixtures. Both functions belong to the pinned
configured image, but neither belongs to its 1,012-function BusyBox trace.
**This step adds zero BusyBox-traced functions.**

## Verifier-native form and soundness

The source `ring_buffer_event` header contains unsigned `type_len:5` and
`time_delta:27` fields in one 32-bit storage unit, followed by a flexible
array. The source readers keep whole-word loads, masks, the full-word
null-padding comparison, length-word reads and every branch. The outer
reader skips an extension header with the source's bounded zero-or-eight
byte offset, then directly calls the original `rb_event_length` body.
Neither reader imports storage, assembly or an external callee.

The compiled fixture constructs a private 272-byte backing allocation from
the exact source BTF header. It supplies the actual extent and lifetime;
the header's four-byte BTF size does not describe the whole allocation.
There is no constructor export in this two-reader closure, so the fixture
initializes the source fields explicitly. Entry, fixture and both Linux
readers remain four named BPF subprograms. This is a complete caller-context
test, not independent admission of either reader as a public export.

The initial object failed stock admission because LLVM and ELF marked
`ring_buffer_event_length` private while its source debug metadata still
emitted a global BTF function. The verifier consequently checked it with
only the independently described nullable four-byte argument:

```text
Validating ring_buffer_event_length() func#2...
110: R1=mem_or_null(id=13,sz=4) R10=fp0
R6 invalid mem access 'mem_or_null'
```

The harness now invokes the existing C++ `ebpfos-abi-debug` pass after LLVM
internalization. It aligns debug visibility with the function's actual
LLVM linkage, preserving source types, scopes and instructions. That
private helper's BTF linkage becomes static; the public driver remains
global. **Both executable sections are byte-identical to the rejected
control.** This represents the already-private compiled closure faithfully;
it supplies no allocation facts and changes no checker or verifier limit.
Truly public exports still require their own typed extent/lifetime contract.
The four earlier pilot objects replayed through this phase are entirely
byte-identical, including BTF; their original execution counts are retained.

## Inputs and limits

Each reader runs 8,192 cases: all 32 first-header types, all 32 following
types, and eight length/delta profiles. Length words range over 0, 4, 116,
120, 124, 128, 252 and 256; deltas include zero, one, the high bit and the
27-bit maximum. The backing allocation covers every read and the largest
declared extent including the optional eight-byte prefix.

Comparison preserves the full unsigned 32-bit results: 36 distinct results
for the inner reader and 38 for the outer, including `UINT32_MAX`. That
sentinel is the source's null-padding/undefined-format result, not a Boolean
success. Some profiles, including repeated extension headers and zero short
explicit lengths, are format diagnostics rather than records claimed to be
published by a live producer. The test proves reader behavior on the stated
backing bytes, not ring-buffer construction, concurrent publication or
reclamation. Signed, spanning, packed, volatile or atomic fields, bitfield
updates and pointer-union provenance remain unproven.

Together with `tracefs_d_revalidate`, these are three actual unsigned
bitfield-read functions. Only the tracefs reader is BusyBox-traced.

## Admission and execution identities

Source is Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3,
from `/workspaces/canonical/20261006-2d3e88d9f/`. The separately identified
execution test image is `7.1.8-00303-g48cdc9785170`, GCC 13.3.0 / GNU ld
2.42. Native and BPF guests have four vCPUs and 3,072 MiB; both report
status zero. The ordinary stock syscall verifier processes **274
instructions**, unchanged limit 1,000,000, maximum two states per
instruction, 18 total and peak states. JIT output is **710 bytes / four
subprograms**. The test uses no project runtime or native kernel substitute
for a source callee, and does not establish an all-eBPF boot.

The exact object also passes fresh stock admission on the canonical image,
whose syscall test-run support is absent. Its BTF records retain all four
bodies. M2's evidence join matches source/final graphs, the loaded object
and the paired output; execution evidence belongs to the identified test
image, not the canonical image.

## Evidence and reproduction

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --fixture events --retain-members \
  --results results/v-event-bitfield-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

The untracked compressed evidence is
`results/v-event-bitfield-closures-2d3e88d-20261007.tar.gz`: **61 checked
payloads, 26,433,056 bytes**, SHA256
`bcf31249c15f43fcccdc0653b79cce234c0287134b7b7e4fa4c3ec4327717bb8`.
It contains original/optimized/final IR, graphs, exact source BTF layouts,
source and fixture snapshots, C++ plugins, object/disassembly, commands,
image/config/compiler identities, both guest logs and raw stock admission.
Object SHA256 is
`f23b07e96c52c99f2f22b06fcb753db9e7ad0b2c7e6b53c925395e0576518211`.
The actual execution image and verifier source are retained in the earlier
list-pilot archive cited in [its report](TYPE-CLOSURE-LISTS.md).

The failed global-BTF control is retained separately as
`results/v-event-bitfield-global-btf-control-2d3e88d-20261007.tar.gz`,
**21,629,588 bytes**, SHA256
`3bf90c30aa73259dbf93b86c9af90d7013fa34694812fdf7155bac8a931436d8`.
It has zero admitted/running objects, full native outputs and raw stock
rejection; there is no independently measured per-root rejection verdict.
The canonical admission and joined outcomes are retained in
`results/v-event-bitfield-canonical-admission-2d3e88d-20261007.tar.gz`:
**14 checked payloads, 2,495,028 bytes**, SHA256
`3a079cdb6e36d2713ce46fe2b9fe641efbf2ca89b2a1b5396d9c9b21261312e7`.

**Run counts: 2 accepted / 2 running, classes (a)/(b)/(c) 0/0/0 for the
selected successful closure, 16,384 cases / zero differences.** Lane totals
are nine distinct configured-image accepted/running roots, seven
BusyBox-traced roots unchanged, and 22,272 distinct paired cases with zero
differences. Constructors and repeated source callees are not additional
roots. This does not change the whole-configuration class counts.
