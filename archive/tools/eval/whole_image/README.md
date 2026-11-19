# Retired whole-image entry fragments

`scope_class_compile.py` and `scope_class_load.py` are preserved byte-for-byte from
`ec9013eb6d`. They formerly compared separate compiler preparations and launched
separate loader guests. Neither is in the current evaluation command registry,
and no current build, job, test or configuration calls them.

They are historical source records, not runnable replacement entry points.
Their original configurations, inventory references and raw evidence stay at
their recorded paths. The metadata-only terminal-authority reader remains in
`tools/eval/whole_image/scope_terminal_authority.py`; its JSON writer no longer
imports the retired loader and keeps the same format and error behavior.

`scope_header_rebuild.py`, `scope_callx_replay.py` and `scope_codegen.py`
preserve three further retired builders byte-for-byte from `5fac13f739`.
Their handlers likewise have no current registry, build, job or library
caller. The live `scope_codegen.sections` reader remains at its original
module path with an unchanged function body, used by retained object, BTF
and trusted-tier reports. No archived compiler or builder is executed.

`scope_composition.py`, `scope_extract_variants.py` and `scope_arguments.py`
preserve the disconnected C/E preparation, variant extraction and argument
scan builders byte-for-byte from `aef11fbc88`. Their handlers have no current
registry/build/job caller. The live `scope_arguments.read_rows` and
`summarize` keep their original module path and function bodies for saved
observations. The separate context-inventory reader, including its report-only
path, remains in place.

`scope_fixture.py`, `scope_follow.py` and `scope_result_width.py` retain the
disconnected synthetic-fixture launcher, finite-worker supervisor and
normalization/codegen comparison byte-for-byte from `d36fc70a99`. Current
`scope_fixture.result` and `scope_follow.packed`, `identifiers`, `publish`
keep their module paths and function bodies for saved outcomes. The synthetic
C fixtures remain at their original paths. The old builders are not current
commands or alternative pipelines.

`resume_open_image.py` preserves the retired recovery handler byte-for-byte
from `cf570b4439`. `hub_checks_entry.py` preserves that revision's `watch`
and `main` function bodies, with their entry-only imports. It is a historical
fragment whose other globals belong to the original module. Neither command
is in the current registry. Every remaining hub library function and module
value stays at its original path; saved readers and scoped library callers
do not import this fragment.
`run_entry.py` preserves the original `main` parser/watch function from
`tools/eval/whole_image/run.py` at `ec9013eb6d`, plus its argparse import.
The function body is unchanged. This is a historical fragment whose globals
belong to that original module, not a relocated runnable command.

The evaluation registry no longer exposes `run`, and no tracked Python caller
invokes this entry. The live module retains every compiler-stage API and
module value. Historical report text and configs remain unchanged. No source
snapshot, build or guest was run during the move. The live pointer is
[tools/eval/whole_image/README.md](../../../../tools/eval/whole_image/README.md).

`open_image_watch_entry.py` preserves the original 88-line `main` supervisor
entry from `open_image_watch.py` at `c6c6b4fe92`, plus its argparse import.
It was absent from the command registry and had no direct entry guard or
tracked Python caller. The live module keeps all receipt/reporting helpers,
including `published_run`, with unchanged bodies and module values. This
fragment requires its original module globals and is not a runnable command.
