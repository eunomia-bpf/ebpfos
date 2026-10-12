# Reuse CAS inputs after each terminal compiler row

Raw: `results/wk-20261012T115821Z/terminal-input-links/`. [CSV extract](wk-20261012T115821Z-terminal-input-links.csv).

The active full wave has 6,588 completed emitted rows with 13,176 paired compressed unit/object files occupying 2,171,375,616 allocated bytes. Full compilation, admission and closure remain pending. The existing whole-join reuse hook leaves these duplicates allocated until every function finishes, while shared disk usage has returned to 84%.

The retained compiler source shows each unique function's output writes and CAS save precede its terminal `rows/<id>.json.gz` write. The later `compiled_calls.retain` scans emitted objects and updates the call table; it does not rewrite these unit/object files. This per-function publication is therefore an earlier immutable boundary. The selector accepts only a complete matching-ID emitted row with both output files present. Unfinished, truncated, failed, mismatched or unpaired rows stay outside the selection. `selected-rows.json.gz` freezes this measured subset before inventory publication.

Thirty-seven focused host tests pass, including a new negative selection control. The existing decoded-byte equality and missing/invalid-blob controls remain in force. After this analysis and extract are pushed, only the selected IDs may use the existing helper to replace duplicate paths with links to their equal compressed CAS bodies. The live cache lease protects those bodies; pending function outputs stay writable in their own paths. The joined hook still handles remaining units later. No canonical input is copied, no compiler or verifier result changes, and no KVM execution is added. Actual linking and reclaimed allocation remain pending.
