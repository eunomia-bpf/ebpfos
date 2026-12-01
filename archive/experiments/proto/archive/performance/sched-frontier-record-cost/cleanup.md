# Finished PX2 raw-output retirement

After measurement, analysis, small CSVs and the U/V/P/RT handoff were pushed as
`dd98e024f84808fa7251c10974bca399ddef3faa`, all readers had finished.
The current raw run and the older pushed callback-layout diagnostic were
physically removed, freeing 1,101,520,896 allocated bytes (1.03 GiB).
[Exact paths and pushed citations](retirement.csv). No own `.build` trees
remain; other workstreams' build trees and outputs were untouched.

Every removed result had an analysis and CSV on origin/main. Open readers and
working directories were checked before deletion. Current-run input copies,
derived native link output, controller binaries, guest files and compressed
logs are gone. Committed compiler code, analyses, layouts of selected sites,
counts, identities, timings and failure extracts remain. Fresh replay needs
regenerated inputs; RT's newer live object is not silently the frozen 106-root
measurement. No inactive compressed archive was created.
