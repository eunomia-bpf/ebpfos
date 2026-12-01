# Native scalar-field imports on the 6531 pin

The C++ splitter emits argument index, constant offset and width for native
bodies whose only writes are integer stores into arguments or local stack
objects. It rejects pointer/integer escapes, unknown or indirect callees,
recursion, inline assembly, global stores, atomics and volatile accesses.
Calls to previously proven read-only bodies are allowed. Closure mode stays
available. No source or IR text is parsed by a Python code generator.

The C++ authority generator checks every external store against the matching
BTF struct size and rejects overlap with pointer fields, including unions.
This admits a conservative class of non-sleeping scalar-field mutators;
buffer sizes, sleeping operations, returned reference lifetimes and RCU
mutations still require separate contracts. Generated entries use the
standard kfunc set. On this kernel pin trusted BTF struct arguments are the
upstream default; `KF_TRUSTED_ARGS` was removed. No verifier change is used.

## Matching image and execution

The 1,006-function cohort uses pin 6531fb1b5, LLVM 18.1.3 and the previous
U round's frozen R compiler assets. The native image is rebuilt with the new
registration. The initial extraction emits 830 store records for 277 native
bodies. Twenty selected native imports have these contracts. The final
provider cut and the image select the same 175 native IDs and flags, with
four context IDs and 77 existing COMMON IDs: 256 total, within the unchanged
bound. Selection uses observed admissions and first-denial counts rather
than a hand-written callee list.

The provider seed advances from 22 to all 24 previously admitted functions.
All current objects are loaded again with the stock verifier and all current
admissions are substituted together for BusyBox. Guests use four vCPUs and
2 GiB under the shared KVM lock; kernel/LTO work uses the shared build lock.

| Measure | Previous U round | Full scalar-write round | Change |
|---|---:|---:|---:|
| Compiled | 791 | 824 | +33 |
| Stock-verifier admitted and bound | 24 | 24 | 0 |
| Clean exercised functions | 21 | 22 | +1 |
| Native permission first failures | 234 | 242 | +8 |
| Container-offset first failures | 120 | 121 | +1 |
| Distinct-kfunc limit first failures | 18 | 18 | 0 |
| KOperation permission first failures | 3 | 3 | 0 |

The three observed denied callees (`avg_vruntime`, `d_flags_for_inode`,
`set_tracefs_inode_owner`) now pass permission resolution. Their callers
`place_entity`, `__d_instantiate` and `tracefs_permission` all then fail with
**R1 must be referenced or trusted**. This is pointer-trust work for workstream V;
the upstream check is preserved. **Zero functions newly move past load**.
No existing admission is lost. Eleven additional permission first failures
are exposed elsewhere, giving the net increase of eight.

Unlike the previous round's retained 947 outcomes and rebuilt 59 roots,
this round rebuilds all 1,006 functions with the existing ABI fallback cut.
The 33 new objects previously stopped at call argument limits (23), small
return limits (9) or a no-CFI record (1). This is an overall recipe gain,
not an isolated effect of the new registration class. All 24 admissions
are the same functions as before. `kernfs_active`, previously uncalled,
is exercised 32 times this run; the extra clean-running function is
workload coverage, not a new admission from registration.

The composed guest makes 5,890 compiled calls with zero fallbacks, equal
BusyBox stdout and no first divergence. Eighty-two edges bind previously
admitted compiled exports (63 before). Static native candidate edges rise
from 42,972 to 51,370 after the full ABI fallback cut exposes dependencies;
per-root counts are recorded. Dynamic native-call `D_L` remains unmeasured.
The eighteen distinct-kfunc-limit failures remain; no budget is raised.

Of the remaining 242 permission rows, 143 need mutation effects, 70 need
returned-reference lifetime contracts, 13 need buffer size/type contracts,
three fail the new scalar-write bounds/storage check, and thirteen fall in
other context, foreign-pointer, return or argument classes. None is denied
because the selected table exceeds registration capacity. Full native
import coverage is not claimed.

Host regressions cover accepted scalar/void mutators and rejected pointer
stores, escaped pointers, unknown calls, recursion, atomics, volatile stores,
dynamic offsets, BTF bounds and overlapping pointer fields. The runtime
suite passes nine tests with two skips using the frozen entry plugin.
An initial build attempted the removed `KF_TRUSTED_ARGS` flag and failed
before execution; it is retained as a diagnostic trial, not a guest result.
A shared ABI dictionary was later overwritten by the newer e8e round. This
partial build was stopped and its objects discarded. The final build uses a
private dictionary emitted from 6531 BTF by the frozen C++ ABI pass. The
completed extraction is reused; all final objects are rebuilt.

Raw evidence: `results/u-argument-writes-6531-20261006.tar.gz`. Large IR and
images stay under `.build`; unused earlier cut archives were removed.
