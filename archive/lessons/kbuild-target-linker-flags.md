# Kbuild final helpers need the native target's linker flags

P C5's native storage repair exposed an image-preparation error, retained in the
[workstream CSV](../../experiments/p-compiler/results.csv) and
[configuration](../../experiments/p-compiler/c5/flexible-native-config.json).
The native image linked and the compiler bound its restored VAR, but KVM stopped
before Linux serial output. The previously working image still booted. Reading
the stopped guest's VGA buffer through QMP exposed the decompressor error:
`Alignment of LOAD segment isn't multiple of 2MB`.

The shortened command invoked `scripts/Makefile.vmlinux` from a different make
target. The main Makefile exports `LDFLAGS_vmlinux` specifically for its native
`vmlinux` target, including x86's `-z max-page-size=0x200000`. The helper therefore
received no native target flags and produced 4 KiB PT_LOAD alignment. Calling
the helper with the actual expanded native flags restores the upstream target's
behavior; those flags must not leak into the separate decompressor link.
Increasing the boot memory reservation did not repair the alignment error.

A second manual-command error came from `make --eval`: its injected target also
became the default in recursive make processes. Kconfig preparation then selected
the injected boot recipe instead of its normal default. Ending the injected
snippet with an empty `.DEFAULT_GOAL :=` lets each makefile select its own first
target. The ordinary explicit final-link target remains selectable.

A retained-BTF fixture wrapper also needs to answer Kbuild's `--version`
query. Returning success without a version made Kconfig clear the BTF options
before the final helper ran. Forward that query to the real configured native
encoder, and restore the saved configuration after such a failed preparation.
The retained-type completion itself still uses the existing C++ storage tool.

Starting from finalized native BTF also requires the existing retained-resolution
path: preserve its IDs and retain its native contracts and per-CPU layout.
Fresh resolution tried to append the same per-CPU view again and refused it.
ID resolution and patching still run; the production relinker already selects
this mode when it receives retained BTF.

These are build-command errors, separate from native BTF allocation descriptions
and verifier acceptance. Preserve the failed guests and actual helper commands;
a host link or a larger reservation does not establish a working KVM image.
