# Named loss feedback in every completed report

The full-run reporter now records every original function that loses its
own-body admission or closure, including closure-only losses. Each row
keeps its new normalized cause, actual diagnostic, own-body state, BusyBox
flag and cause-based triage owner. A separate cause ranking exposes these
regressions in STATUS. Causal commits remain unassigned when the saved
compiler/image context cannot isolate them.

The publisher commits the analysis, count extract and named loss CSV parts
together. Each part is at most 1 MB, preserves UTF-8 diagnostics and can be
rebuilt from compact archived summaries after raw retirement. Existing
comparison rules still exclude diagnostic prefixes, unknown or changed
canonical inputs, and benchmark runs as production baselines.

Host readback of `212637Z` → `025513Z` checks 20,965 originals and reproduces
all 88 own-body losses, all 63 closure losses and both BusyBox closure losses.
Every named diagnostic and owner matches the already-pushed
[loss table](wk-admission-losses-20261013.csv). Twenty-six host tests pass,
including publication path selection, archived reconstruction, entry stops
versus closure-only losses, and byte-bounded CSV splitting. These checks
make zero compiler or KVM calls and add no admissions.

Compressed sources, commands, test output, generated loss table and readback:
`results/wk-20261013T081005Z/automatic-loss-feedback/`.
[Key CSV](wk-automatic-loss-feedback-20261013.csv). The active run keeps its
compiler, image and limits; its existing reporting boundary reloads this
stateless reporter after all verification work joins.
