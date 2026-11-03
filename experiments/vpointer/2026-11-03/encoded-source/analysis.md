# Exact original/native compressed storage binding (G)

## Question and result status

Can original Native IR recover the exact allocation and C value expression
when optimized native DWARF has no usable variable location, without granting
unchecked pointer, write, field or lifetime authority?

The focused controlled load comparison is complete: 39 original pointer-class
roots, verified **0 -> 4**, trusted **39 -> 35**, native **0 -> 0**. Both arms
use the same newly described Native49 machine image; the control retains old
source binding. Newly verified: `check_tsc_unstable`, `is_console_locked`,
`oops_may_print`, `blk_rq_timeout`. The complete 3471-root replay gives **133 -> 137 verified**,
**3338 -> 3334 trusted**, **0 -> 0 native**, with **4 newly verified and zero
lost verified**. All 55 after-arm batches finish successfully. No new whole-image M2 share is
claimed.

## Generic repair and safety boundary

Extend the existing `sourceScalarVariables` and `EncodedStorageValues` paths.
The original Native49 LLVM module, not proposed replacement code, supplies a
concrete one-bit definition and its affine C value expression. The existing
strong linkage, exact unique/nonoverlapping ELF allocation and persistent
section checks still identify the physical one-byte cell. A complete native
BTF integer must describe the logical C type. Missing locations therefore do
not require guessing that the larger C integer is a Boolean or exposing its
larger logical extent as physical memory.

The producer adds an unsigned physical VAR and the existing encoded-value
contract, plus an automatically derived `ebpfos.storage.encoded_source:`
witness. Length-delimited fields preserve the original normalized source
path, declaration line/name/scope, logical integer name/width/encoding and
exact affine factor/constant. Native49 IR lacks file checksums here; the
existing absolute-path source identity is used. Native local definitions
must retain their exact linker spelling. The witness is not a hand-authored
per-function annotation and does not assert a complete memory contract.

The source binder must reproduce every witness field, retain a unique source
declaration and the exact native allocation, and pass the existing physical
unsigned-integer and contract checks. Its existing proof accepts only direct,
nonvolatile, nonatomic one-bit loads/stores. Existing normalization loads the
physical byte and truncates to the original low bit; stores zero-extend a
canonical bit. Existing `boundStores` repeats the representation proof and
checks every actual store. No typed-store, field, pointer or lifetime rule is
changed. Unsupported views remain ordinary unresolved symbol references and
receive their actual verifier decision, including the trusted tier.

All instances satisfying these automatically derived conditions use the same
rule. There are no function-name predicates, native demotions, pre-compiler
filters, arbitrary bounds, ordinary-path checks, calls or wrappers. Bit-width
normalization is the existing encoded-storage lowering. For example,
`check_tsc_unstable` gains an explicit low-bit mask after its byte load,
preserving LLVM's original one-bit read semantics; this is arithmetic rather
than a new branch, exception or pointer check. The native-DWARF-only encoded
route retains its previous matching requirements.

## Setup and validation

The control is the completed original 3471-root Native49/AOT51 pointer class
from `../ir-fragments/`. Before verified count is 133. Relink the same retained
Native49 `native.o`, preserving the native verifier implementation, and add
only recovered storage metadata through the existing relinker. The producer
recovers **43 persistent cells**. The native graph comparison preserves all
**73701 prior types**, their schemas and DATASEC coordinates (zero rebases).
The original symbol inventory identifies 39 candidate modules, of which 37
reference the actual added cells. Rebind all 39; reuse the other 3432 modules
because they reference none of the surveyed names, all old native schemas are
unchanged, and the frozen binder SDK differs only in `EncodedStorageValues`.
Its old single-tag route is unchanged. All 3471 roots receive actual fresh
normal-verifier load attempts in batches of at most 64, in 2048 MiB KVM guests.

`config.json` and `whole-class-config.json` identify inputs, compiler snapshots,
relink arguments and raw receipts. `results.csv` holds the focused comparison;
whole-class CSVs retain each original function, both tiers/classes and complete
residual diagnostics. A cleared first rejection is not counted as verified.

The existing two focused host tests cover recovery without native locations,
C logical-type and parent-layout boundaries, exact source identity/value
mismatches, extra VAR/wrapper/physical contracts, escaped addresses and wider
uncomposed physical source users. No host test item is added. The existing
encoded-storage KVM differential test is extended to the missing-location
route: independently compiled native C and compiled BPF use separate fixture
cells and compare all five encodings across 4096 transitions. That fixture
proves normalization semantics, not in-place native storage execution; the
class loads separately exercise real native allocation/BTF binding.

## Whole-class outcome

| Outcome / first rejection | Before | After |
| --- | ---: | ---: |
| Verified | 133 | 137 |
| Trusted | 3338 | 3334 |
| Native | 0 | 0 |
| pointer_provenance | 2063 | 2036 |
| field_authority | 289 | 302 |
| native_call_contract | 399 | 407 |
| btf_metadata | 335 | 336 |
| offset_bounds | 57 | 58 |
| memory_bounds | 51 | 51 |

Every other first-rejection count is unchanged. Of the 27 cleared pointer
first rejections, four verify and 23 next fail on field authority (13), native
call contracts (8), BTF metadata (1) or offset bounds (1). The full per-root
transitions and remaining causes are retained in the CSVs. All 133 prior
admissions remain verified. Executable sections are unchanged for 3449 roots;
22 reflect the existing encoded-width normalization. No new call or runtime
check is introduced.

Focused host validation: **2 passed in 7.75 seconds**. Existing encoded-storage
KVM differential fixture: **1 passed in 141.59 seconds**, **4096 comparisons,
zero errors, ordinary tier**, with all four original C helper bodies validated.
The initial diagnostic's incomplete pointer-width vocabulary stopped before
loading; adding the actual 64-bit native word/pointer vocabulary fixes the
fixture setup, and the terminal retry passes. No failed setup is credited as
an executed comparison.

## Successors, limits and next step

Focused pointer rejections fall **36 -> 9**. Its 35 remaining trusted roots
fail on field authority (14), native-call contracts (10), pointer provenance
(9), BTF metadata (1) or offset bounds (1). `vmstat_cpu_online` now reaches
`R2 unbounded memory access`. Native-call contracts remain VERIFY-owned.
The next VPOINTER repair is E: enclosing-object extents and offset bounds.
Before any P-style source capability work, check VERIFY's actual site to avoid
duplicate ownership. This step changes no P mechanism.

The planning estimate in
`experiments/verifier/2026-11-03-reachable/analysis.md` is conditional. This
bounded G result is neither complete G coverage nor a new image measurement.
No design file or six-number measurement command is changed or run.

## Cleanup

Removed only completed owned kernel-link intermediates after live command,
mapping and exact script/config-input reference checks. Kept images, raw
receipts, analyses and current inputs. Also removed a superseded diagnostic
LLVM text dump after retaining its relevant source metadata, and an incomplete
setup output before retrying the same relink. Receipts name every retired file.
Reclaimed **1051389952 allocated bytes** this turn; previous-turn cleanup
is excluded. Completed intermediates from this new link were also retired
after the final images existed; neither load job uses them. All owned jobs
finish before publication. `config.json` retains final test, replay and cleanup
receipts.
