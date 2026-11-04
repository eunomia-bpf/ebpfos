# Explicit retirement of superseded queued CSV paths

Raw: `results/wk-open-image-20261019T033119Z/publication-csv-supersession/`. The active matched-prefix report grew its `functions.csv` beyond the 1 MB extract bound and emitted numbered parts. The old file was removed correctly, but its earlier queued path survived. Reconstructing the exact 3904-row queued prefix from the new parts matches its original SHA byte for byte; no verdict is lost. [Key data](supersession.csv).

The publication API now accepts explicit removed paths from the table writer. Tracked extracts commit a deletion; untracked queued extracts are removed from the queue. A missing file without explicit retirement still stops publication, and a recreated path is preserved. The prefix writer reports the actual before/after table names. The repair changes no compiler, verifier, kernel, guest limit or admission. Existing KVM raw remains in both cited census epochs. Focused local-Git tests and their compressed output are retained here; no new guest run is claimed.

All 18 local-Git publication controls and five named-prefix comparison controls pass. The replacement snapshot retains all 4,160 rows from the observed transition; the exact earlier 3,904-row prefix and both host test logs remain compressed in the cited raw directory.
