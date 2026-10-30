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
