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

The November 18 BPF bit-test selection repeats the context trap. Job 1470
applies a two-line `JSET`/closing-brace hunk with fuzz 1 at offset +873,
beside the final brace instead of the branch definitions. That misplaced
insertion conflicts with the following native-sequences patch, so CMake
fails before compilation or a guest. Commit bb8199df78 includes the adjacent
JSLE and ALU definitions as context. Job 1471 then builds and passes the
existing six-program scalar oracle, including all four new mask forms.
The subset image boot is separately queued; the scalar result does not
claim it already ran. A successful patch application or line number alone
does not establish the insertion site. Raw failure and correction stay in
the canonical tree's raw/steps-20261118-bit-test-{selected,anchored}/.
