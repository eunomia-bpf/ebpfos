# A pipe can retain shared file storage and methods after the file closes

The [native KVM prototype](../../experiments/proto/spliced-pipe-page-ownership/README.md)
compared ordinary writes with file-to-pipe `splice`. All 48 spliced seeds
retained the actual source page and never merged with a later ordinary write,
even for a one-byte seed. Copy controls used independent pages and merged in
all 32 cases with room. Both pipe endpoints stayed in ordinary mode.

The spliced buffer had flags 0, a retained file offset and a different
operations table from the later anonymous buffer. Flags 0 describe an
ordinary stream buffer that cannot merge. All 24 changes to a spliced source's
first byte appeared in pipe reads; copied queue bytes remained unchanged.
Queued data therefore included live shared storage, rather than only a
snapshot of its byte values.

In all 24 spliced cases that closed the source before reading, the first
page's file-cache mapping disappeared while its queued data and stored
confirm/release methods remained. Reads still returned every queued byte.
The module dropped its temporary source-file and folio references before
close; they did not extend the measured lifetime.

Migration must preserve sharing and the decisions in buffer metadata.
Turning a shared buffer into an independent byte copy can suppress later
source changes; treating every ordinary buffer as mergeable can alter shared
file storage. Retirement must follow queued page and operation references:
closing the original file does not remove all objects that can still use
those methods. This experiment retained native code and did not execute a
migration or unload an old implementation.

[Analysis and the adjacent 41,952-byte CSV](../../experiments/proto/spliced-pipe-page-ownership/analysis.md)
cover `results/px1-spliced-pipe-page-ownership-20261010a/`, with retained
compressed raw. There are 96 cases, 480 actual buffer snapshots, 131,712
returned bytes and zero byte loss. These bounded native observations do not
prove general reclamation, compiled replacement or stock-verifier admission.
