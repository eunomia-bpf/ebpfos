The current evaluation commands are registered in `tools/eval/commands.py`.
`run.py` retains the shared compiler-stage and retained-result APIs used by
the current pipeline and libraries. It has no command-line entry.

Its retired parser/watch entry is preserved in
[archive/tools/eval/whole_image](../../../archive/tools/eval/whole_image/README.md).
Historical rerun descriptions are records of their original interface.

The same archive retains the disconnected class-comparison, header-rebuild,
register-call replay and scope-codegen builders. The active saved-ELF section
reader remains in `scope_codegen.py`; terminal-authority metadata reporting
retains its JSON writer without importing a retired guest loader. Saved
report calculations, raw inputs and current registered commands are retained.

`scope_arguments.py` likewise retains saved-observation readers and summaries;
its historical compiler scan, the C/E preparation comparison and the old
prepared-variant extractor are preserved in that archive. The separate
context-inventory report-only path stays active.

`open_image_watch.py` keeps its receipt/reporting library APIs, including
`published_run`; its unregistered supervisor entry is retained in the same
archive. Historical class builders archived by the preceding cleanup remain
separate from these live helper libraries.
