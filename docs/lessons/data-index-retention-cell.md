# Retention text replaced the data-index CSV links

The retained-data index has seven Markdown cells. Its trailing pipe belongs
to the last cell when a row is split on ` | `; negative indexing must account
for that representation.

## Evidence and cause

On 2026-10-10, commit `7fbc7eb07` added supplemental CSVs for the
[historical MC record](../history/data/p-mc-configured-20261009T055520Z.tar.gz.md).
The temporary editor first appended links to cell 5, then assigned retention
text to `cells[-2]`. The split produced seven elements, so `-2` selected that
same CSV cell. The published row lost its links and kept the old final
retention text. [Observed cells and repair](data-index-retention-cell.csv)
retain the actual failing row and correction. No MC raw was deleted during
this mistake; its analysis and CSV files remained published.

The repair strips boundary pipes before naming all seven cells, restores the
complete current extract list and changes the final retention cell. It checks
that every companion resolves and is pushed before publishing the row.
This repairs evidence navigation, not compiler semantics or admission.

## Trade-off and rule location

A manual selected-line edit keeps other lanes' rows intact but still needs
correct field coordinates. Splitting with implicit boundary delimiters makes
negative positions easy to confuse; explicit normalized columns expose the
actual link and retention fields. [AGENTS.md](../../AGENTS.md) owns explicit
path commits and analysis/extract publication before raw deletion. This adds
no product check or new provenance requirement.
