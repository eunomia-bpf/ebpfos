# Integer-union source closures, 2026-10-07

`can_vma_merge_left` and `can_vma_merge_right`, real functions in the
1,012-root `2d3e88d9f` BusyBox cohort, both compile with their complete source
closures, pass the stock verifier and run in four-vCPU KVM. A separate
native guest executes their original Linux source bodies on the same
fixtures: **2,048 paired cases / zero differences**.

| Root (`mm/vma.c`) | Complete source closure | Cases | True results | Admitted | Running |
| --- | --- | ---: | ---: | ---: | ---: |
| `can_vma_merge_left` | root + `is_mergeable_anon_vma` | 1,024 | 12 | 1 | 1 |
| `can_vma_merge_right` | root + `is_mergeable_anon_vma` | 1,024 | 12 | 1 | 1 |

## What this tests

The source reads `vm_area_struct`'s flag union and
`vma_merge_struct`'s `vm_flags`/`vma_flags` union through the typed flag-struct
view. Both occupy the same 64-bit storage in the source BTF. The fixture
writes `merge.vm_flags` through the integer alternative, then the original
Linux bodies read it through `vma_flags`. Their flag difference and mask
operations must preserve the underlying bits, including high bits.

The fixture varies zero versus high-bit base patterns and eight differences:
equal flags, the ignored 2,048 bit, write/shared bits, bits 63 and 47, all
bits, and a combination of ignored and significant bits. These storage
patterns test integer semantics; they do not assert that every pattern is a
legal live MM configuration. Other dimensions are absent/present target,
adjacency, file identity, page offset, nullable anon identity and
empty/singleton lists. Both positive and negative outcomes occur.

The right-side fixture uses `can_merge_left=false`, so the additional
cross-VMA anon compatibility branch is outside coverage. Middle and
copied-from VMAs are absent. There is no pointer-union alternative, tagged
pointer, concurrent mutation or bitfield update in this proof subset.

## Compiler, admission and execution

The C++/libbpf extraction and testing pipeline is the same as the
[list-predicate closure test](TYPE-CLOSURE-LISTS.md). It selects unmodified
original IR, preserves all reachable source definitions and checks the
linked driver's full closure. No source function is hand rewritten and no
source callee is replaced. `--retain-members` applies `noinline` to all
selected source members in both arms, retaining the shared anon-VMA callee
and both roots as direct BPF subprograms for body accounting. No new type
rule or broad rollout is added for this test:
the source already has exact integer-storage paths and the driver supplies
verifier-known private objects through direct calls.

These closures have no constructor exports. The eBPF fixture constructor
builds actual BTF-layout VMA/merge/list records on its own stack and uses
read-only fixture identities in the object's data. The entry receives only
`(function, seed)`. It imports no guest-native object or callee and introduces
no per-call object copying. There are five final subprograms: entry, fixture
constructor and three original source members. Source and final graphs are
archived.

The stock verifier processes **2,213 instructions** against its unchanged
1,000,000 limit, maximum nine states per instruction, 223 total states and
135 peak states. The JIT emits **1,160 bytes over five subprograms**. Each
root executes all 1,024 distinct seeds. Both complete row sequences and the
per-function input sets match; neither missing nor duplicate inputs qualify.

The native arm is the original x86 source IR linked with identical fixture
code and run as a process inside the separate Linux guest. It tests these
read-only source closures, not a live VMA owner or all-eBPF kernel boot.
Both guests use four vCPUs and 3,072 MiB, return status zero and are stopped
by the host after their completion markers.

Actual identities are unchanged from the list test: canonical Linux source
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3, pinned libbpf,
and test image `7.1.8-00303-g48cdc9785170` (GCC 13.3.0 / GNU ld 2.42).
The image contains old project options, unused by these ordinary syscall
programs. The archived release verifier source and image/config identify
execution; the verifier and its limits are unchanged. This is not a
canonical-image execution or a new whole-cohort census. A fresh load of
that exact object on the canonical four-vCPU image also passes, retaining
all three source BTF body names. M2's evidence join checks the actual loaded
object, source/final graphs and paired KVM outputs. The canonical image's
test-run operation is unavailable, so only admission uses that image.

The first fixture compile failed because the BTF header defines `bool`
without C's `false` macro. The fixture now passes zero; the failure log is
retained. The previously completed list pair is rerun after the harness
generalization, to verify the default case and loader arguments too.

## Evidence and reproduction

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --fixture flags --retain-members --results results/v-union-closures-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
```

Raw: `results/v-union-retained-2d3e88d-20261007.tar.gz`, including original
and lowered IR, BTF fixture types, source/final closure graphs, source/tool
snapshots, commands, object/disassembly, both full KVM logs, the stock
verifier log, per-function results and image identities. BPF object SHA256:
`92f1e62a23ab436afc51d78a93b2f1544c7b2ed851beee5a9761a49749c9bd56`.
Expanded results are retired only after checking the archive's payload
manifest. The default list pair's regression evidence is
`results/v-list-closure-regression-2d3e88d-20261007.tar.gz`.
The retained-member archive has 51 checked payloads, 34,182,130 compressed
bytes, SHA256
`a48ec6fc35d85629507891a66b2c019d27c593d1f7c83aaee32c9fc95e354748`.
Canonical stock admission and body records are in
`results/v-union-canonical-admission-2d3e88d-20261007.tar.gz`.
Its 13 checked payloads occupy 2,501,582 compressed bytes, SHA256
`fad1c9bda33a8552db0dd40b602ecd6393b41902f90cf60d2a2af0494cc17a09`.
The first ordinary-O2 variant in
`results/v-union-closures-2d3e88d-20261007.tar.gz` also matched all cases,
but inlined the shared source callee: 1,964 verified instructions, 1,079 JIT
bytes over four subprograms. Its 53 payloads occupy 34,183,871 compressed
bytes, SHA256
`ee50ac6075a452327d575248ea3fa6854f6a0457a05d7c5a2ec73f673ff1b893`.
It is retained as an optimization control, not counted again.
The list regression has 46 checked payloads, 21,739,720 compressed bytes,
SHA256 `20e0b92628c132883cd3fc5d5c507899b83c67c179450fb1f928285b6b8d156a`.
It repeats both roots' stock admission and all 768 matching cases; repetitions
are not added to the distinct-root count. M2's original-source closure
join accepts exactly the four roots recorded in
[`type-closure-outcomes.json`](type-closure-outcomes.json), with the caller
restrictions preserved.

**End counts: 2 compiled / 2 accepted / 2 running; classes (a)/(b)/(c)
0/0/0; 2,048 paired cases / zero differences.** Across the two pilot
selections there are four distinct accepted/running roots. This establishes
the tested integer-union subset; pointer unions and bitfields remain
unproven by paired closure tests.
