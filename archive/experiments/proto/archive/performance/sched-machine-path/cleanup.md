# Finished raw retirement

After analyses and CSVs in `20d0a9e63` and `9a9991184` were pushed,
removed the two PX2-owned result trees in [cleanup.csv](cleanup.csv):
379846656 allocated file bytes, 1029 files.
A fresh /proc file-descriptor and mapping scan found zero readers.
The accounting tree contains source extracts only; its timing study was
cancelled before compiler changes or execution.

No canonical IR, BTF, image, other workstream result or build input was removed.
PX2 has zero .build trees. The native/provider inputs remain in RT's retained
build; source, instruction bytes, small tables, identities and reproduction
instructions remain committed. Historical raw paths in the analyses now
name retired evidence, not files expected to exist.
