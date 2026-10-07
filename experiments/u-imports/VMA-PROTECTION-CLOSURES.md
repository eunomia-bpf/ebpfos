# Private VMA protection closure — 2026-10-07

The original canonical Linux `2d3e88d9f` / LLVM18.1.3 source closure compiles,
passes the stock verifier and runs together:

| Source body | Compiled | Stock admitted | Running | New configured-image credit |
| --- | ---: | ---: | ---: | ---: |
| `vma_set_page_prot` | 1 | 1 | 1 | 1 |
| `vma_wants_writenotify` | 1 | 1 | 1 | 0 |
| `vma_fs_can_writeback` | 1 | 1 | 1 | 0 |

The two helpers repeat [V's earlier closure](../v-verifier/TYPE-CLOSURE-VMA-NOTIFY.md).
The new writer is in the matching saved image map and historical BusyBox trace
(38 events). Both source call edges remain, and the actual admitted program
contains all three source bodies, the driver and its fixture callback. The
object has **zero undefined symbols and external source implementations**.

## Compiler form and private owner

The source protection computation, notification branch and local volatile
read stay intact. The write analysis records exactly the original volatile
eight-byte `vm_area_struct.vm_page_prot.pgprot` store at offset 24; five other
write records describe private source stack operations. The current C++
component linker retains actual `protection_map`, `__supported_pte_mask` and
zero-initialized `noop_backing_dev_info` definitions. No protection table,
protection algorithm or native object is recreated by the fixture.

The production instruction pass now invokes the existing LLVM MC private
bit-string-update lifter, previously reached by V's diagnostic pipeline.
The two source non-LOCK bit updates lift (`changed=2 unmapped=0`), retaining
volatile accesses and compiler barriers. Aligned, unescaped private storage
and unused flags remain required; shared, published, unaligned or LOCK
updates remain unsupported. No new native primitive or verifier permission
is introduced.

Saved source BTF contains duplicate recursive VMA and ops records from
different compilation units. Standard libbpf structural deduplication maps
equivalent records to one source description; genuinely different layouts
remain distinct and rejected. Fixture records reached through an argument's
members are selected from that exact BTF graph, with by-value traversal and
at most one pointer hop. A tag name alone cannot select an unrelated layout.
Neither rule changes a guest BTF type, pointer kind, lifetime or write authority.

The compiled fixture owns an aligned 192-byte VMA and 112-byte ops record,
with NULL file/mapping state. Callback-presence profiles use actual compiled
`fixture_fault` addresses, with its real declared prototype. The driver calls
that export separately; the Linux predicates only inspect its presence.
After the source call, fixture pointer identities are checked before clearing
those cells for address-independent observation. All 192 VMA and 112 ops
bytes are compared, including flags, protection and every unrelated byte;
VMA guards are checked. Copies into the answer buffer are observations only,
not source-object copy-in or staged writeback.

The [design and limits](../../docs/idioms/kernel-writes.md#private-vma-protection-update-pilot-design)
preceded the measured pilot. Actual bounded caller allocations supply the
stock verifier's writable pointer facts. L1 needs no additional operation
for this private subset. General shared write authority, mmap synchronization,
real file/mapping writeback, source ops-table callback invocation, CPU-dependent
later mask updates, hardware page-table effects, ownership transfer, switching
and all-eBPF boot remain unproven.

## Measured result and failures

Separate **four-vCPU native and BPF KVM guests match 1,024 paired cases,
zero differences**. Every low permission/shared-bit combination is covered;
four callback-presence profiles have 256 cases each. Six initial and five
final protection values occur; 760 cases change the protection. Neighboring
SOFTDIRTY/HUGETLB/UFFD_WP/PFNMAP storage bits and an initial high protection
bit vary. Some source features are configured out; those inputs do not prove
the absent feature. The full normalized object state, rather than a digest,
is retained on every row. The native arm executes the original source and
x86 assembly separately, providing the protection oracle.

The exact object also passes fresh canonical four-vCPU stock admission:
**10,352 analyzed instructions**, unchanged **1,000,000 limit**;
max states 13 / total 413 / peak 114. Actual loaded BTF retains all five
program bodies: **five JIT subprograms, 2,271 JIT bytes**. Execution uses
the separately identified `e5604910b` NET/test-run bed; canonical admission
uses the original NET=n image. Saved IR/raw BTF/config/maps supply the source;
the overwritten canonical ELF is not used. There is no kernel change.

The archive preserves four failed attempts. First, the production pass
leaves two bit updates unlifted. Second, equivalent duplicate VMA BTF records
stop fixture generation. Third, the larger byte-comparison fixture exceeds
BPF codegen's stack budget. Moving observation reads to the answer buffer
allows codegen; fourth, stock admission rejects a combined stack of 528 bytes.
The final fixture removes redundant guards around the read-only ops record,
retaining VMA guards and full normalized post-state. Source bodies and verifier
limits remain unchanged. All three final guests complete successfully.

All **76 write-contract controls** pass, including exact member-derived
fixture selection and conflicting-layout refusal. Production MC host
comparison matches **24,192 complete word-array pairs**; seven unsafe controls
remain unlifted. ELF/entrypoint checks, the 100,000-call runtime reference
model and **185 M2 working-checkout host tests** pass. Python producers
removed by `bf36c005` remain absent (0/82).

Net new scoped source credit: **one compiled/admitted/running function**;
U's contribution **32→33**, private writers/consumers **28→29**. Repeated V
helpers receive no new credit. Latest M2 set is **52/21,462** (`98fe0bd3`),
including the prior RTC aggregate result and V's CPU-capacity update; this
writer awaits its join. Complete-subsystem/switching admissions remain zero.

Raw: `results/u-vma-protection-closures-20261007.tar.gz`, **158 byte-verified
files, 529,165 payload bytes**, SHA-256
`b01d557f09bedbfeea5b7b9a7b12ce66061c3d391421146a377fb2251b8a9ee5`.
Cited source/final bitcode, exact object, header and binaries stay in
`.build/u-vma-protection-closures/`; exact object SHA-256
`4a9009c8a025ca55d9cf146f0d0b738150c1b2fec01f1e9ac95340d079f1d586`.
Own redundant intermediate outputs and expanded logs are removed after
recorded hashes and byte-for-byte archive readback.

Reproduce with the current C++ linker (the measured run reused the prior
RTC pilot's linker; its binary/source identities are recorded):

```sh
mkdir -p .build/u-vma-protection-closures
sh tools/componentizer/component_link/build.sh \
  .build/u-vma-protection-closures/component-link \
  .build/u-vma-protection-closures/subprograms.so
python3 experiments/u-imports/run-write-closures.py --pilot vmaprot \
  --source-linker .build/u-vma-protection-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-vma-protection-closures \
  --results results/u-vma-protection-closures-20261007
```
