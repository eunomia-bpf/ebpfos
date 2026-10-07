# Private load-accounting closure — 2026-10-07

| Original canonical source body | Compiled | Stock admitted | Running | New credit |
| --- | ---: | ---: | ---: | ---: |
| `do_timer` | 1 | 1 | 1 | 1 |
| `calc_global_load` | 1 | 1 | 1 | 1 |

The original canonical Linux `2d3e88d9f` / LLVM18.1.3 closure keeps its
direct `do_timer` → `calc_global_load` edge. Actual loaded BTF records both
source bodies and the compiled fixture driver. No unresolved call, inline
assembly or undefined object symbol remains. `calc_global_load` appears in
the historical BusyBox trace (five events); `do_timer` is a configured image
function outside that trace. This adds two configured-source proofs and one
historically executed-source proof, not an all-eBPF BusyBox execution.

## Compiler form

The C++ write analysis now describes writes to a defined source global using
its unique matching-image BTF `VAR`. Its LLVM storage must structurally match
the complete BTF layout. Every write must cover complete scalar leaves at a
statically established offset. Original addresses, widths, volatility,
atomics and ordering remain unchanged. The new metadata carries the actual
global's identity separately from argument fields; it grants no permission.
Missing or ambiguous BTF, external/thread-local/externally initialized
storage, incompatible layouts, dynamic extents and partial scalar writes
remain refused. Pointer publication and union writes remain unsupported.

This source closure writes five eight-byte leaves: `avenrun[0..2]`, volatile
`calc_load_update`, and `jiffies_64`. The C++ component linker retains the
actual initializers of those objects and `calc_load_tasks`. No source
definition or load-average algorithm is reconstructed by the fixture.

The original linked IR has a declaration for linker-defined `jiffies`, which
the saved map places at the same address as `jiffies_64`. The linker's optional
`--data-symbols` rule resolves only a required data declaration to exactly one
initialized definition at that same nonzero address, with an identical LLVM
storage shape and address space. Ambiguous or incompatible storage fails;
different addresses stay unresolved. Address equality is a build-time
witness: no native address, object import, function binding or runtime lookup
enters the output. Both source clock names use one compiled data definition.
No per-function spelling case is present in either compiler rule.

The [design](../../docs/idioms/kernel-writes.md#defined-source-globals-pilot-design)
preceded the pilot. The driver owns an isolated instance of all four source
globals, initializes its test inputs directly, calls both original exports
in each order, and records the complete final 48-byte state plus two
intermediate words. It checks that the clock increment and read-only active
counter are preserved. Answer copies are observations, not source-object
copy-in or staged writeback. L1 adds no operation for this private subset.

## Measured result

Separate **four-vCPU native and BPF KVM guests match 1,024 paired cases,
zero differences**. Both source exports run on every case. Each call order
has 192 zero-update, 264 one-update and 56 two-update cases. There are 256
unsigned clock-wrap cases and 224 negative-active-count cases. Initial load
estimates include zero, large values and all-one words; comparisons retain
the full unsigned values rather than hashes.

The exact object also passes fresh stock admission in the canonical
four-vCPU NET=n image: **430 analyzed instructions**, unchanged
**1,000,000 limit**, max states per instruction 2 / total 28 / peak 28;
**three JIT subprograms, 816 JIT bytes**. Execution uses the separately
identified `e5604910b` NET/test-run bed. Source IR, saved raw BTF, config,
symbol map and image identities are recorded; the overwritten canonical
ELF is not used. There is no kernel change or native substitution.

All **76 prior write controls**, **11 global-write controls**, **seven data
alias controls**, the existing compiled caller-context/codegen controls and
**197 M2 working-checkout host tests** pass. The global controls also compare
the original store/atomic instructions before and after contract generation.
Same-size different storage shapes, partial writes and ambiguous aliases are
explicit negative controls. Removed Python product generators remain absent
(0/82); Python only orchestrates the tools and records their reports.

U's distinct source contributions move **33→35 compiled/admitted/running
(+2 each)**, private writers/consumers **29→31**. M2's latest published set is
**53/21,462** (`b0f05cf6`), including the preceding VMA writer; these two new
bodies await its independent join. General shared field authority, scheduler
locking, timer interrupt context, SMP synchronization, ownership transfer,
switching and all-eBPF boot remain unproven. Complete subsystem/switching
admissions stay zero. General locking/allocation/owned-reference pilots stay
at zero; this private global-data result does not claim those idioms.

Raw: `results/u-global-write-closures-20261007.tar.gz`, **65 byte-verified
files, 410,967 payload bytes**, SHA-256
`1921fb0bd57c171c0b9c6858997bebb2bc4ef108e9faf46affc5b5effa269092`.
Cited source/final IR,
object, source-BTF fixture declaration, linker and executable test artifacts
remain under `.build/u-global-write-closures/`; redundant intermediate and
inspection outputs (231,692,590 bytes) are deleted after recording their
hashes and fully verifying the archive. Expanded raw results are also removed.
Object SHA-256:
`1a52c74196ad2ed2e17761b8781653585b7036063124ee0c88d99d4dce0b761a`.
Final IR SHA-256:
`362cf2a6d24687f8e22b3e5931ee51f6fc7e8d3da1841c67df78537f7748341e`.

## Reproduce

```sh
mkdir -p .build/u-global-write-closures
tools/componentizer/component_link/build.sh .build/u-global-write-closures/component-link
python3 experiments/u-imports/run-write-closures.py --pilot globalload \
  --source-linker .build/u-global-write-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-global-write-closures \
  --results results/u-global-write-closures-20261007
python3 tools/componentizer/idioms/test_global_write_contract.py \
  --tool .build/u-global-write-closures/write-contract
python3 tools/componentizer/component_link/test-data-aliases.py \
  --tool .build/u-global-write-closures/component-link
```
