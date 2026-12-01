# Missing candidate slices looked like a zero-candidate result

A chained analysis pass cannot interpret an absent input directory as an empty semantic frontier. Silently scanning the new report directory instead of the original candidate slices falsely reports that no candidates exist.

## What happened

On 2026-10-02 [9ccdc01f](https://github.com/eunomia-bpf/ebpfos/commit/9ccdc01f) repaired U's follow-on recursive closure scanner. The [complete recursive-leaf record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/P-RECURSIVE-LEAF.md) says it initially reported zero candidates because it looked for original C slices beside the newly generated result table. The scanner gained an explicit `--candidate-slices` input and failed if that directory was absent. Reusing the original same-build slices, the three-dependency pass examined 16 parents and 18 provider names; none closed because of real external references, writable state or missing source definitions. Raw: `results/u-imports-three-deps-20261002/promotions.tsv`. This was host analysis; no new KVM admission or execution occurred, and the reconciled earlier coverage remained unchanged.

## Root cause

The record identifies a path assumption that conflated output location with input ownership. Inference: zero discovered files was treated as a valid empty candidate set without establishing that the intended analysis inputs were available.

## Options and trade-offs

An implicit adjacent directory is convenient but fails when reports are chained. Passing the original slice directory explicitly costs a small orchestration change and preserves the actual compiler input; failing on its absence catches the observed bug. Regenerating slices also works at extra build cost, but copying canonical IR to every stage wastes shared disk. This rule grants no source authority, changes no stock verifier behavior and yields no runtime performance claim. Today's C++ compiler analyses likewise need actual input facts; Python may arrange inputs and reports without becoming a product code generator.

## Decision and rule location

The scanner made its slice input explicit and rejected missing directories. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest evidence and shared-workspace handling; [Design Measurement](../../docs/design.md) owns reporting actual compiler outcomes. This is an input-error check justified by a demonstrated false result, not a new product admission gate.

## Notice it early

Run a chained pass from a different report directory and remove its expected analysis input. Missing input must be distinguishable from a completed analysis with no candidates.
