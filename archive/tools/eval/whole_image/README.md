These two retired class-comparison builders are preserved byte-for-byte from
`ec9013eb6d`. They formerly compared separate compiler preparations and launched
separate loader guests. Neither is in the current evaluation command registry,
and no current build, job, test or configuration calls them.

They are historical source records, not runnable replacement entry points.
Their original configurations, inventory references and raw evidence stay at
their recorded paths. The metadata-only terminal-authority reader remains in
`tools/eval/whole_image/scope_terminal_authority.py`; its JSON writer no longer
imports the retired loader and keeps the same format and error behavior.
