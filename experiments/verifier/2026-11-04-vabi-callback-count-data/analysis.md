# Direct callback data through checked incoming protocols

## Question and scope

Can the existing typed callback-data producer retain the original record when
an own-body callback formal has a checked mandatory/count protocol, instead of
an explicit callback NULL guard? This is C direct scope only. No callback
targets are followed through callee chains. T is finished and V stays stopped.
The implementation backlog and landed VERIFY/VPOINTER work were checked:
provider effects and general pointer/global producers remain separate work.

## Generic repair

The unguarded leaf of the existing callback-target collector may now be an
exact original callback formal accepted by requiresIncomingCallback, including
its checked unsigned 32/64-bit count domain. This reuses the existing producer
and shared source proof. Cast/escape/vararg/qualified/erased/incomplete forms
retain their previous contracts.

Data must still have the identical original complete pointer-bearing record.
Existing role, qualifier, address-space, owner access and NULL-domain checks
remain. Forwarding without a source access retains a nullable typed input.
Ordinary callers must prove its exact typed object or permitted literal NULL;
each callback call still checks its own non-NULL data requirement. There is
no LLVM nonnull optimizer assumption, instruction, target/effect grant,
scalar-to-pointer capability, field/lifetime relaxation, provider annotation
or function-specific rule. No verifier, JIT or tier rule changed.

## Setup

Both freshly linked frontends share an immutable main 7e505bdb7c SDK and the
modified LLVM 18 backend. Baseline uses the pre-change header; candidate uses
this producer repair. Preprocessed frontends and actual link commands remain
under /workspaces/vabi-inputs/callback-count-data-2026-11-04.

Both arms use the retained common count-protocol kernel associated with
published kernel 0b258056c, its BTF/config and recorded common working overlay.
No kernel change/link, whole Native49 rebuild, full make test or tools.eval
measure ran. The Native49/load IR inputs remain fixed.

E9 ran first: 250 sample roots plus 25 extra records, 271 configured loads per
arm and four absent extras. Its inherited capability labels are plan labels,
not full C delivery. Then both arms freshly emitted and loaded C310: 212
original unsized-callback plus 98 original callx roots, 620 canonical attempts.
Config and CSVs link the recipes and raw receipts under
results/vabi-callback-count-data-2026-11-04.

## Results

| Comparison | Before | After |
|---|---:|---:|
| C310 callback-data trust refusals | 5 | 2 |
| C310 verified | 7/310 | 7/310 |
| C310 trusted | 268 | 268 |
| C310 pipeline_bug | 35 | 35 |
| C310 callx target refusals | 71 | 71 |
| C310 input-buffer refusals | 4 | 4 |
| C310 pointer-provenance first refusals | 52 | 55 |
| E9 sample verified | 3/250 | 3/250 |
| E9 sample trusted | 211 | 211 |
| E9 sample pipeline_bug | 36 | 36 |
| Focused compiled-call admissions | 14/41 | 17/41 |

**Newly verified canonical functions: 0. Lost verified functions: 0.** No
rejection moved to Native. Three checked nominal data ABIs compose with the
prior callback/count work, but all three functions remain trusted.

| Cleared data-trust refusal | Descriptor change | Next first rejection |
|---|---|---|
| filemap_read_folio | Nullable typed file and accessed typed folio | Possibly NULL pointer passed to trusted arg0 |
| open_related_ns | Nullable typed namespace | Possibly NULL pointer passed to trusted arg0 |
| uart_console_write | Nullable typed port, callback/count tag retained | Possibly NULL pointer passed to trusted arg0 |

Exactly these three canonical objects change. All 310 executable-section sets
are identical; 307 whole objects are identical. E9's 275 emission records
retain byte-identical objects and all sample barrier counts are unchanged.
The remaining two data-trust diagnostics are R2 in serial8250_set_ldisc and
serial8250_set_termios. Other first refusals remain visible in results.csv.

## Focused validation and fixture correction

The existing host harness passes **94 controls**, preserving instructions,
contracts and idempotence; no pytest item was added. New controls include
mandatory/count data, signed/partial counts, erased/different data formals and
escaping callbacks.

The existing required-callback KVM check passes **82 loads**, 41 per arm:
14 before, 17 after. New admissions cover unsigned 32/64-bit counted data and
a zero-count typed-data caller. Scalar addresses, incompatible callback
prototypes, explicit untrusted roles, erased data, nonzero NULL callbacks,
and nullable forwarding without an access remain rejected.
All 41 focused executable-section sets are identical. Six accepted zero-count
controls execute 256 inputs each: **1536 results zero**, no execution errors
and no Native callback invoked. These focused admissions/executions do not
establish canonical gains or component publication.

The initial focused run failed fixture expectations: the generated task
record used signed char against the captured kernel's unsigned-char ABI.
The raw traces retain the complete BTF mismatch. The fixture now uses
-funsigned-char for those native-header cases, matching the established
fixture path. No production BTF matching rule was relaxed. The corrected KVM
run passes in 27.58 seconds. Failed and final traces remain separate.

## Resources, cleanup and limits

Memory was checked before guests. E9 waited inside this turn when available
memory fell below 12 GB and resumed after recovery. Only one own guest ran
at a time; no whole-kernel job ran. All own jobs finished before cleanup.

Initial inspection found no superseded unreferenced own scratch or running
jobs. After completion, exact-byte hardlink deduplication preserved all named
paths and reclaimed **344068096 allocated bytes** across 949 paths. Removing
/var/tmp/vabi-callback-count-data reclaimed **25018368 allocated bytes**.
Total this turn: **369086464 allocated bytes reclaimed**. No peer scratch or
named historical input was removed. Retained /workspaces/vabi-inputs uses
11481206784 allocated bytes, below 15 GB.

This establishes nominal callback-data progress. It does not establish target
publication/closure, Native effects, general lifetime, or a non-NULL invariant
for forwarding-only data. Next C work must derive remaining direct callback
protocols from actual source and BTF obligations; it cannot erase the observed
NULL-data refusals.

## Forward publication correction

The first publication reused the preceding input directory. Commit
e2556f89d5 contains only these six report files under the prior step's commit
message; its already-applied patches changed no code. A forward implementation
commit selects this step's input directory, owns the four code/test/doc
patches and reports the correct 5 -> 2 target comparison. The accidentally
overwritten prior input receipt was restored to 2301f41890. No foreign draft
was changed and no commit was rewritten.
