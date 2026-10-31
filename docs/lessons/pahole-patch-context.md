# Pahole insertion patches need source context

Applying the linkage-name patch before the old line-only insertion hunks moved
the ABI helper inside an existing function and the static-storage helper into
a comment. A patch dry run accepted those locations; the encoder build then
failed. The IMAGE startup-source repair replaces those line-only hunks with
ordinary source context, preserving the ABI and storage rules.

The combined patches now apply after one another and build the existing
encoder. Renamed-function, alias, section-relative object and storage controls
pass, including unchanged allocated machine bytes. The minimal kernel rebuild
contains the renamed startup function BTF. This establishes metadata repair;
it does not establish an AOT boot. Retained checks are in
`results/rung1-minimal/pahole-patch-application.log`,
`results/rung1-minimal/pahole-storage-controls-final.log` and
`results/rung1-minimal/native-btf-build-restart.log`.

The 2026-10-31 packed-argument repair also exposed a patch-state trap: GNU
`patch -R --dry-run --batch` can ignore `-R` on a clean source and succeed with
forward application. The existing encoder builder now uses `--force` for the
reverse check and actual patch steps. It applies storage, native ABI and
linkage patches in that order; the clean release composition matches the built
source. An earlier unpatched binary passing ordinary controls did not establish
packed-stack FUNC retention. See `results/verifier-packed-arguments/` for the
failed extended control, corrected build and real KVM execution.
