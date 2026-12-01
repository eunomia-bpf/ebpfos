# A debug prefix map did not reproduce LLVM source identity

## What happened

The [October 14 selected-image recovery/CSV](../history/wk-runs/wk-20261014T025937Z-input-retirement.md)
rebuilt pinned native source through a private source export. Its Clang recipe
used `-ffile-prefix-map` to map that export to the kernel source path, but the
emitted LLVM `source_filename` still named the private export. Instructions
and debug records before the ThinLTO summary matched the original after
excluding the module display name and `source_filename`; internal GUIDs in
the ThinLTO summary differed. The inline object's SHA256 changed from
`c1357a7fcde9` to `8dc3f5a23a46`, and the initial full image did not match.

A Clang `-ivfsoverlay` mapping the original absolute source filename to the
unchanged pinned C file, with `use-external-name: false`, recompiles the inline
object to the exact original `c1357a7fcde9` hash. It writes no kernel source
file and copies no canonical IR/BTF/image. The ordinary image/ELF hash checks
still decide whether the whole-image checkpoint can resume; a matching inline
object alone does not establish matching image bytes or any admission gain.
The subsequent full relink reproduces the first inexact image/ELF hashes
unchanged (`e05acd86190a` / `656fd0795639`). Correcting the inline source identity
therefore does not account for the remaining full-image mismatch. Neither
candidate is supplied to KVM, and the watcher still awaits the exact originals.
Commands, both filename/hash observations, the overlay and full relink output
are compressed under
`results/wk-20261014T025937Z/selected-image-relink/vfs-source-recovery/`.

## Root cause

Debug path normalization and LLVM module source identity are different inputs.
Identical function IR and debug records do not establish identical ThinLTO
bitcode or a reproducible linked image when `source_filename` changes.

## Options and trade-offs

Retaining the exact consumed object is simplest. Rebuilding with a virtual
source path preserves the original compiler input name without overwriting a
shared checkout; it still requires the original source, headers and recipe.
Changing descriptor checks to accept a different image would lose the frozen
measurement identity and is not a recovery. This concerns reproducibility,
not verifier semantics, budgets or runtime behavior.

## Notice it early

Compare the emitted `source_filename` and ThinLTO summaries as well as debug
paths when a source relocation changes a supposedly reproducible object.

EXTRACT's W2 execution build uses the same overlay method for private copies
of already published verifier changes and the entry-load repair. Changing an
overlay's external contents does not necessarily invalidate a kernel object:
the dependency file retains the original source name. Invalidate that workstream's
affected scratch object before rebuilding, and inspect the rebuilt object for
the changed call. The interrupted attempt remains in
`results/extract/kernel-entry-build.log`; the rebuilt result is recorded in
`results/extract/kernel-entry-build-v2.log`. Shared source and other workstreams'
objects must stay intact.

## Related lessons

[Complete compiler snapshots](../../docs/dev/lessons/frozen-compiler-header-layout.md),
[measurement identity drift](measurement-identity-drift.md),
[shared disk pressure](../../docs/dev/lessons/disk-pressure.md).
