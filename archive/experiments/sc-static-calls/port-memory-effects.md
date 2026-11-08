# Clock-reader callback effects

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Distinguish decoded scalar port I/O from writes to callback storage | Pending WK; APIC and clock bindings remain open | Existing host MC controls pass; KVM not run |

The C++ effect analysis recognizes the twelve scalar `IN`/`OUT` forms
(8/16/32 bits, immediate/register port). It preserves the source instruction,
attributes and ordering. String I/O retains its memory effects; input register
changes still invalidate later address attribution.

The scoped canonical comparison changes four previously unclassified calls:
one in `acpi_pm_read`, three in `acpi_pm_read_verified`. All ten inspected
source calls remain unchanged. Six calls in the clock-path regression control
retain their effects, including four memory writers. Other unattributed writes
and unassociated updates still prevent target-set closure; no standalone
admission gain is predicted. WK alone supplies the next full count.

[CSV](port-memory-effects-20261010.csv). Raw:
`results/sc-port-memory-effects-20261010.tar.gz` (paired C++ sources and
executables, build/run commands and logs, MC forms, scoped reports,
`check.py`, `checks.json`). LLVM 18.1.3; canonical IR read in place. No image
batch, new closure fixture or execution claim.
