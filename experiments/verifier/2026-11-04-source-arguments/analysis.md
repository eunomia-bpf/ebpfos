# Source argument requirements across extraction

Question: does the existing source precondition inference retain its exact
bounded-memory obligations when lazy source callees become declarations?

The repair extends image_nonnull_arguments and its existing consumers. A lazy
callee is materialized before its real uses and NULL observations are inspected.
The same per-function inference runs before extraction copies a definition's
attributes to its declaration. Its retained byte extent survives body lowering,
and the ordinary BTF contract emitter can add the existing nonnull obligation.
The inferred typed-object consumer also retains that exact extent after the
original mandatory access has been lowered away.

These annotations are caller obligations. They are not LLVM nonnull attributes,
pointer trust, new byte authority or lifetime assumptions. Existing explicit
annotations, optional source branches, zero/dynamic-length paths, unknown
callees, special argument ABIs and source address spaces keep their existing
exclusions. All BPF/global and native calls still use the existing verifier
checks; typed stores, ownership, references and loaded fields are unchanged.
No executable instruction or runtime check is added by this repair.

## Setup and actual loads

Both arms select the exact 49 parameter-origin rows recorded by VERIFY. They
use the same original linked IR, Native49 kernel and production exporter, with
compiler sources from the main snapshot recorded in config.json. Changed
compiler consumers and the BPF frontend were rebuilt. This is a focused replay,
not a repeat or extension of the stopped barrier-removal experiment: there
are no ablation switches. The historical A3 site is only an input label.

| Production result on these 49 roots | Before | After |
| --- | ---: | ---: |
| Next barrier is pointer provenance | 7 | 6 |
| Next barrier is native memory contract | 28 | 29 |
| Next barrier is native sequence | 13 | 13 |
| Next barrier is callback BTF metadata | 1 | 1 |
| Verified | 0 | 0 |

One of the 49, `regs_bounds_sanity_check_branches`, clears its observed nullable
entry-memory arithmetic barrier. It next reaches the complete native memory
contract requirement for `reg_bounds_sanity_check`. The other six currently
observed pointer barriers remain. The other 42 roots are masked by an earlier
production barrier, so their old A3 pointer sites are not claimed cleared.
results.csv joins every original row to both actual tiers and next barriers.

## Validation and limits

The existing required-memory unit test passes all 175 argument cases and 76
contract cases. Its additional checks replay the same source through lazy
bitcode, exercise the per-function summary and module idempotence, and confirm
that emitted summaries do not become premises for all-caller nonnull inference.
NULL-sensitive/conditional calls, unknown calls, byte extents, address spaces
and optional memory controls remain in that existing test.

The focused read-only KVM control passed in 50.20 seconds: four positive
programs executed with expected values, and all eleven invalid callers were
rejected. The existing pytest marker warning remains. Cleanup reclaimed
27832320 allocated bytes of completed own scratch; config.json records
the receipts. The production replay establishes actual verifier/load
decisions, not execution of these Linux root functions. No function is promoted
to native to reduce a rejection count. The 250-function E9 sample has not been
refreshed: it is allowed only after this code lands and at most once per six
hours. The next source-contract work is physical parameter identity and the
remaining required/optional interfaces; typed-field origins follow that work.
