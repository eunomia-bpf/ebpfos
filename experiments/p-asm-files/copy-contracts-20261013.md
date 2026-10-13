# Queued-image copy contracts

Raw: `results/p-copy-contracts-20261013/` (compressed, retained).
[Key CSV](copy-contracts-20261013.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Prepare existing family controls for one shared load batch | 0 original gains; identical REP object retained | Host preparation: no oracle, runner or guest; durable output survives cleanup |
| Remove optional internal-map mmap aliases for every component control | 0 original gains; six REP controls reach verification | 11 copy/REP load controls pass on WK's queued image; zero executions |

Exact copies and zero-length NULL buffers admit. Nonzero NULL and HASH
maybe-NULL sources reject; undersized buffers and ordinary kernel pointers
used as user addresses reject. Actual BTF retains both REP non-null size
contracts, its read-only source, and the empty access-window token. STAC
grants no memory authority. Existing [window/REP differentials](nonnull-contracts-20261012.md)
remain unchanged and were not rerun.

The initial six REP loads stop at ownership with zero processed instructions;
they are setup failures. The identical objects pass their expected verdicts
after loader setup. Initial temporary-output and loader-build failures remain
diagnostics; no verifier or KOperation changed.

Three bounded, owned KVM guests use queued image `6b7397844ac4` in place,
including the failed batch. Each reaches completion, requests power-off, and
is terminated after the configured halt. No whole-image run, canonical copy,
original admission, inference over callers, or queue change is claimed.
