# Private bitfield updates and source construction, 2026-10-07

Two complete original Linux algorithms now pass stock admission and run in
four-vCPU KVM: `alps_decode_buttons_v3` and `kset_init`. Separate native
source oracles match **5,376 paired returns and forty-word states, zero
differences**. ALPS adds one confirmed configured-image function. The
inlined kset constructor remains diagnostic because the unchanged coverage
join requires its source root as a loaded body. Neither function is in the
BusyBox execution trace.

## Source selection and verifier-native form

The read-only C++ LLVM/libbpf scanner now optionally includes integer stores
whose complete constant source-BTF struct view contains bitfields. Across
20,965 configured source definitions it finds **1,430 load sites / 690
functions**, **596 store sites / 297 functions**, and **744 functions** in
their union. The previous load projection matches with multiplicity.
These are candidate storage overlaps, not exhaustive selected-field counts,
union alternatives, write authority, closure admissions or predicted gains.
Nested field offsets are relative to their containing BTF record; access
byte offsets are relative to the recovered outer view.

The selected source bodies have no callees, assembly, global storage or
unresolved imports. Extraction retains every operand dependency and source
algorithm from pinned `linked-ir.bc`; there are no replacement bodies.
`kset_init` has 30 original IR instructions including debug intrinsics;
ALPS has 42. Generated fixture headers use frozen matching raw BTF.

The verifier-native form is an actual live private allocation with its
complete source layout, passed to compiled source code. Ordinary LLVM/BPF
byte loads, masks and stores suffice. BTF supplies layout, not allocation,
lifetime or permission. No new cast, helper, L1 operation, decoder, runtime
guard or verifier rule is required for this subset.

For each storage-byte update, retain `(old & ~mask) | selected_bits` at the
original width. A later source input load can alias an earlier output store:
its order cannot be discarded without a disjointness proof. Preserve source
volatile accesses at their original widths and order. The compiler may
perform ordinary legal optimization on nonvolatile private storage.

## ALPS: six updates, neighbors and overlapping input

The driver allocates the full **40-byte `alps_fields`** object and a separate
six-byte packet. There is no constructor export in this singleton source
closure, so fixture construction is explicit. Every representation byte is
initialized. Source BTF puts eight one-bit fields in byte 36. The original
body updates `left`, `right`, `middle`, `ts_left`, `ts_right` and `ts_middle`,
preserving `first_mp` and `is_mp`.

The first 4,096 inputs cover all 256 packet-byte values and sixteen prior
flag profiles. Packet bits 3 and 7 are ignored by the source; neighboring
object fields and padding vary too. The added 256 inputs pass a legal
unsigned-char view starting at object byte 33, so packet byte 3 aliases the
updated flag byte. They cover all 256 initial flag-byte values.

These overlapping inputs require the original successive reads: bit 4
observes the newly updated bit 2, bit 5 observes bit 4, and so on. Their final
flag values are 0, 10, 245 and 255, determined by the two preserved low bits.
An initial flag of one becomes 245; merging all six assignments against the
initial byte would give a different result. No source branch or access is
rewritten to produce these outputs.

The named source body remains a direct BPF subprogram. A read-only LLVM
inventory confirms **seven byte loads and six byte stores** in it: the old
flag read plus all six packet rereads. The fixture retains **forty volatile
byte observations**. All **174,080 paired byte observations** match, including
unchanged neighbors and padding. The first 4,096 records also match the
earlier disjoint pilot and the composed control's native oracle.

## Kset: source export constructs its own lists

The driver allocates the full **96-byte `kset`**, including its embedded
64-byte `kobject`. Pointer fields start NULL; only integer storage and
padding receive varying byte profiles. It calls the original `kset_init`
export to initialize the reference count, both empty self-linked lists,
the lock word and the four low lifecycle bits.

All 256 prior flag bytes are tested in each of four neighboring-byte banks:
**1,024 cases**. Source byte 84 becomes `(old & 0xf0) | 1`, preserving the
suppression bit and padding. The reference count becomes one, the lock
becomes zero, and neighboring padding is unchanged. Ten actual pointer
observations compare the four self links and six unchanged NULL fields.

The first composed control retained the constructor as a separate callee.
Stock admission rejected its first self-link store with
`cannot spill pointers to stack into stack frame of the caller`, after 119
instructions at the unchanged 1,000,000 limit. The native arm completed
5,120 cases; the composed BPF program admitted/executed none. This is one
program failure, not two independently established source-root failures.

Ordinary LLVM inlining keeps source construction in the allocating frame
and admits the complete algorithm. No pointer store is redirected, no
return ABI is changed, and no bytecode is rewritten. Final IR retains the
original **four volatile pointer stores and one volatile 32-bit store**,
plus **sixteen volatile byte loads and ten volatile pointer loads** for
post-state observations. The 16,384 byte and 10,240 pointer observations
match the separate native oracle. The inline census attributes twelve
non-debug instructions to `kset_init` and retains its embedded list/refcount
source scopes. A census is attribution evidence, not a lineage proof.

The exact object passes canonical stock admission with entry and fixture
bodies. The unchanged source/body join rejects
`measured source root absent from verified program`. This constructor adds
zero confirmed coverage; it proves neither a standalone public constructor
entry nor allocation, registration, reference transfer or concurrent lists.

## Soundness and limits

Complete private allocations establish bounds and lifetime. The driver
supplies the same initialized source-layout bytes in both separate guests.
Original source accesses use their original addresses, widths and ordering.
Output is full byte state or exact fixture identity, with live volatile
observations rather than optimized constant equality flags. The stock
verifier checks the composed programs, without changes to rules or limits.

The ALPS alias test establishes sequential storage semantics in this caller
context. Kset construction establishes private self-link creation in one
frame. Neither proves signed/spanning/packed or atomic bitfields, shared
read-modify-write, MMIO, device input processing, object publication,
reclamation, union-pointer alternatives, public type-only entry contracts,
or switching and migration. These are bounded differential pilots and a
static lowering argument, not a whole-kernel correctness proof.

## Identities, admission and accounting

Source Linux is `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3,
canonical cohort `20261006-2d3e88d9f`. Source IR SHA256 is
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
raw BTF is `2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The changed canonical ELF is not used to generate layouts or re-pinned.

Both execution arms run separately in four-vCPU KVM with Linux
`7.1.8-00303-g48cdc9785170`, image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
The recorded release verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`;
it is not inferred from the moving checkout. ALPS processes **761
instructions**, maximum one state per instruction, seven total/peak states;
kset processes **194 instructions**, seven total/peak states. Both use the
stock 1,000,000 limit. Canonical stock admission loads the byte-identical
objects. Its image lacks syscall test-run; execution uses the separately
identified test bed, not the canonical image.

Object SHA256: ALPS
`337b562581554234f51c642feff7b60cd82740141a777cafed392fdbe68349f8`;
kset `b8029b4833b0c40e61087a739f7979efd910a22af5c01dba75cf805706078713`.
The ALPS source/final/loaded-body and paired-output join succeeds unchanged.
The earlier disjoint ALPS pilot is retained as a baseline, counted once
through the expanded selection. Kset and the failed composed object remain
separate diagnostic/control records in [outcomes](type-closure-outcomes.json).

Reproduce with `run-list-closures.py --fixture alps-alias-updates
--retain-members`, or `--fixture kset-init --allow-root-inlining`, supplying
the canonical directory, its frozen `vmlinux.btf`, a fresh results directory
and the retained test image. `load-closure.py` performs exact-object canonical
admission. Both orchestration scripts produce no source or IR.

**End counts: two selected algorithms admitted/running; one new confirmed
configured-image function. V totals: 19 confirmed accepted/running, eight
traced, 37,952 paired cases. Final selected program classes (a)/(b)/(c):
0/0/0; composed control: 0/1/0.** No cohort recount, rollout or eBPF boot is
claimed. Raw archives, hashes and payload counts follow.

| Archive under `results/` | Payloads | Bytes | SHA256 |
| --- | ---: | ---: | --- |
| `v-bitfield-candidates-20261007.tar.gz` | 11 | 1,194,381 | `10598cd9fe20f452fdb12310051c130195d742cdcfbfd93ab0eca51c647df2f7` |
| `v-bitfield-updates-2d3e88d-20261007-caller-frame-control.tar.gz` | 50 | 26,315,593 | `a9a583184e9eac3ab78199804fe294fe251ee0c4a0ca356ce6228cc4355d6a79` |
| `v-alps-updates-2d3e88d-20261007.tar.gz` | 54 | 26,283,058 | `7020a4162344f139532805026647ae3d29fd6a20a865b21fe4270e222503cb5f` |
| `v-alps-updates-canonical-20261007.tar.gz` | 9 | 2,470,056 | `7c04b1992be35edffbc4c1368e6dcf41a8e1b2d58c849cb5b03a5fc321ebaca8` |
| `v-kset-init-2d3e88d-20261007.tar.gz` | 57 | 26,022,292 | `003c7f5cd0a6f6cd1a46dc4cafd51035a59fa83594a486847150f2e7aa91ce60` |
| `v-kset-init-canonical-20261007.tar.gz` | 9 | 2,454,097 | `c2bce9c8b9ce4c87572a0e91d94fed28c72b6773779d616ae522e7e6d2ad778a` |
| `v-alps-alias-updates-2d3e88d-20261007.tar.gz` | 58 | 26,301,272 | `a7823e1d7bfb6d5527ea21c48c99e582ece60d0c7ccb5077b86e2a1744797f51` |
| `v-alps-alias-updates-canonical-20261007.tar.gz` | 9 | 2,470,160 | `d7c84de0e05949f15b5a13182f59e96e9e20247eca3a1db6e7a80f0e03208432` |
