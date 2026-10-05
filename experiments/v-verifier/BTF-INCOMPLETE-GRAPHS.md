# Incomplete native parameter graphs, 2026-10-05

Three C++ recovery candidates each compile **150** captured cut functions and
admit **seven** in KVM. The broadest candidate reduces first class (a) failures
from **77 to 46**, but adds no admissions. The candidates are reverted because
they do not increase admission coverage. The retained compiler remains
`46662a6d`: **150 compiled / 7 accepted**, classes **77/10/56 (a)/(b)/(c)**.
No composed execution was measured.

## Lost descriptions and candidates

The LLVM API diagnostic finds source forward declarations where the native
function's BTF describes complete records, missing pointer type tags, and
unsized arrays represented differently. LLVM describes C flexible arrays
with zero storage and a constant subrange count of -1; BTF uses zero elements.
The existing complete-graph comparison rejects that representation difference.

All candidates use libbpf's C BTF API and normal LLVM debug descriptions:

1. Permit consistent nested forward declarations when matching a resolved
   native function parameter. Standalone source-value matching stays strict.
   The generated parameter's outer record must remain complete and named.
2. Complete the generated entry's parameter graph from the native prototype,
   including absent pointer tags. Existing fields, qualifiers and explicit
   tags must agree; incompatible or unsupported graphs are skipped. Original
   source function scopes and casts remain intact. LLVM emits the completed
   BTF and standard `arg:untrusted` parameter contract.
3. Normalize zero-storage, count -1 arrays to BTF zero elements in graph
   comparisons. Dynamic bounds and other negative counts remain unsupported.
   No flexible-array element allocation bounds are inferred.

The first candidate annotates one additional parameter, `update_vsyscall`,
and the second completes its graph. Both retain the existing readonly
rejection. Array normalization expands the third candidate to **121 parameter
contracts in 94 post-dispatch modules**, including **57 completed prototypes**.
Codegen retains **104 contracts in 81 objects**, versus 45 in 34 baseline
objects. BTF changes in 49 emitted objects; every executable section remains
identical to its recorded baseline.

## KVM result

| Variant | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recorded retained compiler | 150 | 7 | 77 | 10 | 56 |
| Nested forward matching | 150 | 7 | 77 | 10 | 56 |
| Native entry prototype completion | 150 | 7 | 77 | 10 | 56 |
| Completion plus flexible-array normalization | 150 | 7 | 46 | 17 | 80 |

The broader candidate changes 32 terminal diagnostics:

- Twenty functions encounter ambiguous native record names in stock global-call BTF
  resolution, including `dentry`, `inode`, `page` and `vm_area_struct`.
  Selecting an exact native FUNC and parameter type in the compiler does
  not make the checker's name-based native record candidate set unique.
- Seven expose readonly writes or unbounded pointer arithmetic.
- Four expose remaining pointer/call contracts in the per-CPU bitmap helpers.
- `insert_vmap_area` reaches the negative enclosing-record offset from its
  `rb_node` argument. Its first failure remains class (a).

All seven baseline admissions remain accepted. No verifier or kernel changes,
budget increases, alternative checker, executable rewriting or source
rewrites are involved. A smaller type-failure class is not credited as
execution or admission progress.

The [1,031-row comparison](btf-incomplete-graphs-20261005.tsv) retains earlier
compiler exclusions: **843 extract, 14 entry, 24 codegen** in every arm.
These are the same 188 captured source units as the preceding
[global-call experiment](BTF-CALL-TYPES.md), originally cut with RAW_TRACEPOINT
import authority and loaded with a TRACING typed-export carrier. This is
neither a fresh TRACING authority cut nor the current unified BusyBox census.
Of the originally requested class (a) rows, 18 build, 57 stop at extraction,
three at entry and one at codegen; six of those 18 change diagnostics and none
gain admission. The historical diagnostic 892/222 census is not augmented.

## Verification and evidence

Each candidate loads all 150 objects in four real four-vCPU KVM batches:
**450 complete loads**. Every case-end and guest-end marker is present; each
accepted case has a real program FD. The same unchanged C loader and reporting
classifier are used throughout, with ordinary libbpf loads and no L1 flags.
The 150-object, **551-function** audit finds zero callx, R11 operands or invalid
terminal forms. The previous 30 IR-origin form repairs remain in place.

Seven candidate pipeline tests and eleven source-record cases pass. Tests
check ordinary emitted BTF for completed nested records and pointer tags,
conflicting graphs/tags, idempotence and absence of inferred array bounds.
Native BTF and import tests also pass. Early fixture failures are retained:
Clang emitted a forward declaration in the purported complete native fixture;
an auxiliary native function makes the tested record complete.

After reverting, all 150 rebuilt objects are byte-identical to the recorded
baseline, and the five retained pipeline tests pass. The reverted compiler
source also matches its recorded baseline exactly; no additional KVM reload
is claimed for those identical objects.

An initial harness attempt staged no objects and consequently loaded no
programs. Its four empty guest launches and erroneous parsed diagnostics are
preserved separately and excluded from the load counts. The orchestration
now checks that selected objects exist and that every expected case completes.

Compiler inputs remain the frozen base passes `f2e5abd4`, orchestrator
`f0c2ba5e`, and publisher with the `.text` fix subsequently committed as
`fbf1d53a`. The retained BTF pass is `46662a6d`. Candidate source, final plugin,
forward-only plugin, emitted objects, tests, captured inputs and guest output
are archived at `results/v-btf-incomplete-20261005.tar.gz`. The intermediate
completion-only binary was not separately retained; its objects, compiler
logs and guest output are retained. Removed generators were never restored
or invoked; all 82 deleted paths remain absent.

LLVM/Clang 18.1.3; pinned stock Linux 7.1.8; guest libbpf archive
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
Matching image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
The pinned exit helper still fails `ioperm`; raw harness statuses are retained.

**End counts: retained captured cut 150 compiled / 7 accepted, classes
(a)/(b)/(c) 77/10/56. Reverted broad candidate: 150 / 7, classes 46/17/80.
Composed execution unmeasured; V composed gain 0.**
