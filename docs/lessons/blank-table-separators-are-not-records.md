# Blank table separators were counted as malformed records

The [October 4 import-registration archive](../history/data/u-cut-register-20261004.tar.gz.md) retains `denied-ir-attrs.tsv`, with a named symbol/attributes/definition header and empty physical lines between complete records. The generic results reader counted those empty lists from `csv.reader` as malformed records and kept the archive on an extraction hold.

Skip genuinely empty parsed records before table counts and width checks. Preserve a record containing empty cells: missing values still matter. Parse CSV/TSV before considering separators, since a blank physical line inside a quoted field belongs to that field. The supplemental attribute extract preserves source-line coordinates and complete values; it supplies no new compiler or admission result.

This fixes a reporting defect rather than repairing the raw experiment. A host diagnostic exercises separated complete rows, an explicit empty cell and a quoted multiline field. The [field quoting lesson](report-field-quoting.md) owns the separate requirement to retain embedded tabs and newlines.
