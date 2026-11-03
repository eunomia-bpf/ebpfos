# Retained variadic source bodies

The complete 2,638-root replay produces **verified 0 -> 0**. The generic
compiler repair clears the variadic model notes, but adds no newly verified
canonical function. The focused existing fixture verifies 0 -> 1; that fixture
is separate from the canonical class and receives no M2 credit. The recorded
2,042/21,236 whole-image reference remains unchanged.

## Repair and focused validation

The extractor retains exact direct variadic definitions as available_externally
bodies. The existing SysV integer/pointer specializer now runs before retargeting
and Native va_list lowering. A fixed-signature internal variant executes the
same C body with the actual call operands in its source GP/overflow areas.
Unknown, interposable and unsupported calls keep their original boundary.
Nothing adds an external effect certificate, pointer authority or runtime
check. No function-specific production rule or annotation is used.

Internal symbols remain available for frame records. Revised BTF retains the
actual linkage name and named fixed formals. Only actual operand bytes initialize
the source argument areas; promoted-int padding and absent operands gain no
initialized-byte facts. Native calls and the typed-store rule are unchanged.

The existing extraction host regression passes, including lazy/eager parity,
ordinary declaration retention and the interposable-provider boundary. The
existing variadic KVM control uses the same validator in both arms and compares
4096 inputs with five fields against its unchanged Native C oracle: zero
mismatches in each arm. Its baseline is trusted; its candidate is normally
verified. The final KVM test requires tier 0 and successful BTF loading.

## Complete class result

Both arms compile all 2638 selected definitions. Each arm has 2638 root load
receipts, zero unattempted roots and no Native transfer. Objects, frames and
pools are retained. The original normal load owns the tier; a successful
trusted fallback remains trusted.

| Outcome | Before | After |
| --- | ---: | ---: |
| Verified | 0 | 0 |
| Trusted | 2376 | 2374 |
| Pipeline failure | 262 | 264 |
| Native | 0 | 0 |
| Root logs containing the variadic model note | 2624 | 0 |
| Terminating variadic category | 2 | 0 |

There are 2374 paired normal tier outcomes, zero newly verified roots and no
lost verified root. The full per-root join is [class-results.csv](class-results.csv).
Its cause fields are diagnostic extracts capped at 240 characters; full raw
logs and receipt paths remain under the configured raw class directory.

A tracing argument-model refusal can recover through the Native ABI model
before a later instruction or contract fails. Statistics-only logs omit PCs,
so the shared diagnostic parser now recognizes that recovered variadic prelude
when a later diagnostic proves the attempt continued. It preserves a sole or
last variadic refusal and ignores text after the first verifier statistics.
This reporting correction changes no load result. All 16 focused export host
tests pass, including the recovered and still-terminal cases.

The two actual pre-repair variadic refusals are calls to verbose:
check_reg_type_with_state next rejects a Native incoming-area/prototype mismatch;
process_irq_flag next reaches the source-BTF extern trusted-tier boundary.
Clearing either refusal does not verify its caller.

The candidate's largest trusted successor groups are 888 Native call contracts,
728 pointer-provenance failures and 468 Native sequences. Other groups are
118 memory bounds, 49 BTF prototypes, 37 scalar arguments, 24 register
initialization, 14 offsets, 13 call structures, 11 write authority, 10 BTF
metadata and 14 remaining failures. These are rejection outcomes, not gains.

Two additional pipeline failures must remain visible. cacheinfo_cpu_online
previously loaded trusted and now fails before a normal load on unresolved
strong extern __ebpfos_native_address (-3). early_init_intel previously loaded
trusted and now returns ENOTSUPP (-524) on its trusted fallback after the normal
Native-sequence rejection. Neither is relabeled Native or credited as progress;
focused investigation continues. The other 262 pipeline failures are shared
between arms.

## Collection and reproducibility limits

The exporter originally stopped at the first pipeline failure in a batch.
VABI c056fcdfca keeps its failure receipt and nonzero result, releases the
object and attempts the remaining independent objects. Both final class arms
were rerun with the same retained exporter binary; earlier aborting runs are
excluded. All three existing Native argument KVM cases pass, including a
malformed object followed by an independently verified load. Existing source,
pointer, bounds and typed-store negative controls retain their expected tiers.
An earlier broad context test used unsupported network families in the retained
minimal validator; it receives no validation credit.

Both compiler arms use the frozen recorded source/type image, validator and
SDK, with matched extractor/pass snapshots that exclude foreign declaration
drafts. The one long-lived compiler controller retained the earlier committed
environment recipe in memory when REPRO changed environment discovery during
the run. Both arms therefore use that same earlier machine-feature/static-call
recipe. The experiment does not evaluate that REPRO change, a fresh full-image
build or replacement execution of these Linux functions.

## BTF follow-up and ownership

The prior 1753-root BTF replay's twenty dynptr tag conflicts next produced
three verified, eleven call-side dynptr protocol, three pointer-provenance and
three Native-contract outcomes. Current source still routes registered dynptr
calls through process_dynptr_func; accepting a C entry supplies neither a
managed handle nor its payload lifetime/provenance. Untagged internal helpers
such as __bpf_dynptr_data and __bpf_dynptr_size provide no such resource proof.

VERIFY already owns Native body/effect/contract derivation (including the
read-only body work in e40cb68700); VPOINTER owns carrier/scalar provenance and
source declaration recovery (4838dd6dff, 8810141d8b and subsequent work). The
three pointer and three contract successors stay with those owners. No
call-side dynptr bypass or opaque-word-to-pointer capability is introduced.
VABI's remaining work stays on actual ABI/prototype emission and the two
newly exposed pipeline failures. This class is one zero-gain admission repair
after the preceding dynptr repair's +3; diagnostic/collection fixes add no
admission gain.

## Storage

Deleting superseded preparation, consumed per-arm IR/objects, duplicate provider
maps and the compilation cache reclaimed **22460272640 allocated file bytes**
this turn, including consumed replay intermediates. Deletions checked active
descriptors and preserved every current export object/frame/pool reference.
Owned retained usage before the small regression rebuild was 6010195968 bytes,
below 15 GB. Frozen source, SDK, kernels, prepared replay objects and raw verdict
receipts remain; consumed compiler intermediates must be regenerated to package
again. Config records every retirement receipt and its byte count.
