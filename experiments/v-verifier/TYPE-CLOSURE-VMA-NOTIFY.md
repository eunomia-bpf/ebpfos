# VMA flag-union and callable-pointer closure, 2026-10-07

**Three new configured-image source functions admitted/running:**
`vma_wants_writenotify`, `vma_needs_dirty_tracking` and their original shared
`vma_fs_can_writeback`. Two separate four-vCPU execution guests compare
**4,096 returns and forty-word post-states, zero differences**. Exact-object
canonical stock admission retains all six program bodies. M2's pinned-source,
BTF/body/execution join succeeds. One new source function is BusyBox-traced.

The execution and canonical-admission archives contain the identical object,
SHA256 `af9c771d178f8de6db33b63ee937cd2b0bc9b1fb9e4564cc45cffe1fc42804ee`.

This is a private caller-context flag/callback-presence proof. The file has
NULL mapping; actual inode writeback, callback invocation through Linux's ops
table, concurrent MM lifetime and standalone public contracts remain open.
No native import, substitution, fallback, source-body rewrite, verifier change
or rollout is introduced.

## Original source closure and data

Source Linux: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3.
Original IR SHA256:
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
Raw source BTF SHA256:
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The shared replaced ELF is recorded but not used for fixture generation or
re-pinned. The unchanged saved System.map matches its canonical hash
`72c22af30a79bde3fdbe5adcba2e140ce53da1773ca22e341faeba104db98670`
and contains all three image function names. Only `vma_wants_writenotify`
is in the 1,012-function BusyBox trace, with 38 recorded events.

The source graph is exactly the two roots calling `vma_fs_can_writeback`;
there are no source declarations or unresolved indirect calls. The four
inline-assembly sites are private non-LOCK `btsq` updates constructing local
flag masks. They have no hidden assembly callees. The original algorithm
branches, union storage loads, pointer loads, callback predicates,
protection calculation and source call edges remain intact.

The original storage definitions are also retained: `protection_map` (16
64-bit entries with their actual initializer), `__supported_pte_mask`
(initially all ones), and zero-initialized `noop_backing_dev_info`. The
orchestrator's `--source-global` selectors tell LLVM extraction to retain
these definitions; the C++ dependency audit still rejects an external storage
declaration. This fixes the earlier function-only extraction artifact, not
an unbound native import. No global pointer or runtime Linux object is imported.
The fixture reads the actual source protection table, not a copied table.
These are the original module's initial data values; CPU-dependent later
updates and general component-owned global initialization are not proved.

Fixture declarations come through libbpf's C BTF API. Sizes are 192 bytes for
`vm_area_struct`, 112 for `vm_operations_struct`, 168 for the readonly file
and 152 for `address_space` (not constructed in the final pilot). The active
VMA flag-array union alternative supplies the same eight bytes read through
the legacy `vm_flags` view during protection calculation. All source field
layouts remain unchanged.

## Inputs and exercised paths

The eBPF fixture owns whole private stack VMA/ops objects and an actual
readonly file. Neither selected source closure exposes a construction export.
The 2,048 inputs per root vary the low four permission/shared bits, neighboring
PFNMAP/SOFTDIRTY/HUGETLB/UFFD_WP storage bits, four ops profiles (NULL, empty,
page callback, PFN callback) and absent/present file. The source pin compiles
out some tracking features; varying their bits is not proof of those features.
The file's mapping is always NULL. A protection argument comes from the
original table with a write-bit perturbation for half the inputs; no fixture
implements the source protection algorithm.

`fixture_fault` is a real compiled export with the declared fault callback
prototype. Both callback fields contain its actual address when selected,
not a fabricated nonzero integer. Each request separately directly invokes
that export with a NULL argument its fixture implementation ignores. The
Linux source predicates only inspect the fields. This proves neither an
indirect callback call nor publication/rebinding of a persistent ops table.

Each root has **256 true and 1,792 false results** in both executions.
Positive returns come from the callback-presence branch. The shared source
helper executes its negative PFN/file/mapping paths; its actual writeback
success path is outside the fixture. Protection-check outcomes and subsequent
negative helper returns are not independently distinguishable by these
negative results, so no general protection/writeback functional proof is
claimed.

Every row compares the full flag word, protection argument, normalized file
and ops identities, both callback identities, returned Boolean, fixture-export
result, NULL mapping state and zero-initialized remaining state words.
There is no digest or shortened return. The original source functions do
not write the caller's VMA/ops/file; their mask stores are private locals.
All source bodies and the fixture/export remain direct BPF subprograms.

## Generic compiler repair and soundness

The first build stops at the second source private bit update. LLVM's
capture analysis treats the newly generated volatile load/store address as
capture, although the first update already proved that local address private.
A read-only diagnostic records the actual capture uses; this is a compiler
analysis artifact, not a stock verifier rejection.

The C++ MC helper now retains only the exact load/store instructions it emits
for already-proved private updates. The next capture query excludes their
address operands, which consume the pointer without publishing it. Source
volatile accesses, stored pointer values, unknown calls and genuine publication
remain conservative. Instruction identity is held only within this compiler
pass; no metadata label, runtime check or external annotation grants authority.

The existing lowering still requires aligned, unescaped stack storage and
one decoded non-LOCK BTS/BTR/BTC opcode with unused flags. It preserves signed
bit-string word offsets, bit positions and full storage bytes. Explicit
volatile BPF loads/stores and compiler-memory barriers remain visible to
verification. The split does not establish shared-memory atomicity; source
LOCK prefixes, unaligned storage and shared objects are excluded. Later
escape cannot retroactively invalidate a proved earlier private access, but
an escape that can reach the current update rejects it. No source flag field
is narrowed and no verifier limit is raised.

The host regression compares **24,192 complete 32-/64-bit word-array pairs,
zero differences**, including consecutive set/clear/toggle updates and negative
word indices. Seven controls remain rejected: shared pointer, prior publication,
unaligned storage, LOCK prefix, publication between updates, an unknown call
between updates and an original volatile address access. Host comparison is
compiler diagnostic evidence; the real-source KVM run supplies admission
and execution evidence for the four source updates.

The unsupported-MC first attempt and a subsequent missing `bool` fixture typedef
error are retained as failed build controls. Neither produced a KVM run.
The first larger fixture draft was not executed or admitted. It is preserved
as such; no larger inode/mapping coverage is inferred from it.

## Verifier identities and raw evidence

The execution image is Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0 / ld 2.42,
SHA256 `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Executing stock verifier source SHA256:
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
The retained image metadata comes from the previously cited record-iterator
archive and identifies this image, not the current checkout's verifier.
Native original x86 bodies run as a statically linked process in a separate
four-vCPU guest with the same logical inputs and original initialized data.

The exact object also passes four-vCPU canonical admission on image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Canonical config SHA256:
`758a32380d2a6aa473041b4ddf06d448bfc3982d3e40f20d168f6f666c10e906`.
The same libbpf C API/static library is used (SHA256
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`).
The canonical image lacks syscall test_run support; actual paired execution
uses the separately identified image above. Both stock logs report:

```text
processed 1563 insns (limit 1000000) max_states_per_insn 6 total_states 116 peak_states 115
```

BTF retains the entry, constructor, fixture export and all three original
source functions with actual private prototypes; the exact-object loader
records every verified body. This is a context-specific complete closure,
not independent admission of public pointer signatures or an eBPF boot.

Compressed raw evidence:

- `results/v-vma-notify-typed-2d3e88d-20261007.tar.gz`: original/native/BPF
  artifacts, source/compiler/fixture snapshots, source/final graphs, both
  execution logs, forty-word states, BTF prototypes and identities.
- `results/v-vma-notify-canonical-admission-2d3e88d-20261007.tar.gz`: exact
  object, canonical loader, stock log, verified bodies and joined outcome.
- `results/v-vma-type-controls-2d3e88d-20261007.tar.gz`: original-source/MC
  capture audit, host chain regression and both failed build controls.

Archive SHA256 values, in the same order:
`21f0f2d30d82cd147d50632118ab1b9971f4ef41d0c163f0f2c74ff47ce379e2`,
`6185f9ef61f0ebe01bd250225a4a7e9e4db5c9eb0a8bfce35211bfe5e57bfb0e`,
`8fc515257acd6d9b623c75bf368c1773eb3ab019c0010d7f5983b08f7955d0eb`.

**End counts: +3 accepted/running configured-image source functions, +1
BusyBox-traced function; V totals 15 accepted/running, eight traced and
27,456 paired cases. New selected closure classes (a)/(b)/(c): 0/0/0.
Previous tree classes remain 0/2/0; no broad cohort rerun or all-eBPF boot.**
