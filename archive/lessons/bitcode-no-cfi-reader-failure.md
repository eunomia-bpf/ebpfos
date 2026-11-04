# Matching LLVM version strings did not guarantee readable bitcode

An extracted source unit can fail the LLVM bitcode reader before compiler lowering or stock verification. Equal producer and reader version strings do not make that input valid, and a later successful read does not by itself identify the cause of an earlier failure.

## What happened

The 2026-10-05 [completed c58 native round](../history/m2-busybox-unified-rounds.md#2182814c-first-completed-native-unified-oracle-prior-c58-cohort) retained two `Invalid no_cfi record` failures with both producer and reader identifying LLVM 18.1.3. The dd9 round retained three and [the completed October 6 c850 round](../history/m2-busybox-unified-rounds.md#2026-10-06--first-completed-matching992-unified-baseline) still had three. Evidence: `results/m2-repin-5ed-20261005/prior-c58-composed/report/end-to-end.tsv`, `results/m2-stable-clusters-20261005.tar.gz` and `results/m2-unified-c850-20261006.tar.gz`. The [P GS-load record](../history/2026-10-10-p-planner-rounds.md#gs-load) separately reports `alloc_pid` moving past an earlier no_cfi reader failure; that thirteenth extra object was excluded from the twelve objects attributable to GS lifting. The [stack-CALL record](../history/2026-10-10-p-planner-rounds.md#stack-calls) makes the same distinction for its incidental reader improvement. These records establish observed failures and attribution limits, not a diagnosed serialization defect.

## Root cause

The immediate failure was LLVM rejecting a no_cfi bitcode record while reading a unit. The retained records do not establish why that record was unacceptable or why particular retries differed. A cause such as extraction, malformed serialization or a tool build difference remains an inference to investigate, not a conclusion from the version banner.

## Options and trade-offs

Keeping the unit as an explicit reader failure preserves the complete denominator at little report cost. Re-extracting and reading the same source through the recorded tools can isolate the failure, at compiler and storage cost; reuse canonical IR and compress small diagnostics. Silently dropping the unit inflates coverage. Erasing CFI-related source information merely to obtain readable input risks changing callable-target semantics and needs a separate soundness argument. No unreadable unit has a stock verdict, execution result or runtime performance measurement. Today's [automatic compilation design](../../docs/design.md) requires faithful source translation and honest compiler failures.

## Decision and rule location

The rounds retained these as lower/reader failures, later grouped as `invalid_no_cfi_record` without changing raw reasons or counts. [AGENTS.md](../../AGENTS.md) owns truthful identities and failures; [Implementation](../../docs/implementation.md) requires complete source compilation. **Open:** diagnosing and repairing the reader failure; no repair is established by the cited era evidence.

## Notice it early

Read every extracted unit before crediting lowering, and keep reader diagnostics separate from backend and verifier errors. When a unit starts reading successfully, reproduce it with unchanged extraction/tools before attributing that movement to a later pass.
