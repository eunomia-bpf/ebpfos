# Restoring a base archive overwrote newer compiled objects

An incremental experiment archive can contain a base object set and several later replacements. Extracting them in the wrong order reconstructs an old experiment while leaving the newest table beside it.

## What happened

The [complete 2026-10-06 per-CPU storage record](../history/toolchain-before-end-state/v-native-read-trials/BTF-PERCPU-STORAGE.md) reports restoring 790 objects from a base and later linkage/container/join deltas. The first reconstruction applied the base after a delta and overwrote 66 newer objects. Comparing restored object hashes with the recorded last census caught the error before any guest loaded them. Restoring the base first and chronological deltas afterward made all 790 match. The ensuing paired run remained 790 built/22 admitted with zero new admission and 21 clean exercised providers; none of the 84 changed targets ran. Raw: `results/v-scalar-origins-6531-20261006.tar.gz`.

## Root cause

Inference: archive extraction was treated as unordered retention rather than replay of successive object replacements. File presence and an intact gzip stream did not identify the intended final object set.

## Options and trade-offs

Full archives are simpler to restore but duplicate large outputs. Base-plus-delta retention saves disk and requires ordered reconstruction and checks against actual previously recorded objects. A gzip integrity check detects transport damage but cannot detect a valid older payload. The hash comparison here catches an observed substitution bug; it is experiment verification, not a new admission signature or product provenance gate. It preserves source/stock measurements under [AGENTS.md](../../AGENTS.md) and [Design Measurement](../design.md), with archive effort but no runtime performance claim.

## Decision and rule location

The reconstruction was corrected before loading. [Implementation disk policy](../implementation.md) requires compressed raw output and canonical inputs used in place; [AGENTS.md](../../AGENTS.md) requires honest actual compiler/verifier identities. The observed overlay error is repaired.

## Notice it early

Reconstruct into an owned directory, apply the base before replacements, and compare the actual objects with the selected outcome table before interpreting a replay. Do not overwrite or relabel the historical source archive.
