# A variant sliced by line numbers must be diffed against its source span before it is spliced

2026-11-14, CORE, Q1's upstream fix.

`experiments/usecases/component-composition/versions.py --agent-source` replaces one
definition's text and compiles the whole file through the image's own path. The variant file
therefore has to be the definition exactly: one missing brace moves the file's brace balance,
and the compiler reports the damage far away from the cause.

What happened: `__filemap_add_folio` was extracted from `kernel/mm/filemap.c` with a slice that
ended one line early, dropping the function's closing `}`. The splice put the file's following
definitions inside the function body, and clang reported
`function definition is not allowed here` first at line 977 — 33 lines past the real fault, at
the next function — and then at every later definition, until it hit `-ferror-limit`. Nothing in
the message names the missing brace or the function that lost it.

Cheap checks that catch it, in order of how early they fire:

1. Diff the variant against the source span it came from, with one line of context, and read
   that the only difference is the intended change. For a variant that is "the image's body plus
   one upstream hunk", that diff should be exactly that hunk.
2. Count braces after stripping comments and strings; the count must match. A sliced function is
   balanced on its own, so an imbalance means the slice lost or gained a line.
3. Only then splice. A splice that fails this way costs a full prepare/compile/package job
   (measured: job 890, then job 893 for the same definition).

The same rule covers a variant produced by any tool that copies ranges: `sed -n 'A,Bp'`, an
`awk` block matcher, an edit that moves a body between files. The diff costs a second; the
compile costs minutes and its error points at the wrong line.

2026-11-24: proposal 1483 for clockevents_program_event failed before lowering
because the shared definition scanner's start included the preceding `#endif`.
Replacing that span left CONFIG_GENERIC_CLOCKEVENTS_COUPLED unterminated.
The failed projected input and frontend log are retained in
experiments/usecases/uc2-agent-self-change/will-agent-20261124/clockevents-producer-1483.
The scanner now keeps preceding preprocessor directives outside the definition
span, using its existing comment/string/directive scan. This is a source-input
splice repair; no kernel, compiler, verifier or image is changed.
2026-11-22: whole virtio-net proposal1949 passed image-header syntax but later failed composing the original generated initstub. Its original name embeds counter981/line7295; the upstream body's three removed lines changed the generated name to counter981/line7292. The old name was selected and therefore never lowered in the candidate. Restoring subsequent logical source line numbers with standard #line directives in the existing splice preserves untouched macro-generated entry identities, for both longer and shorter replacements. All roots stay in the catalog; this is source preparation, not a replaceability filter or a verifier/loader refusal. The completed baseline and selected catalog are reused; failed logs remain raw.
