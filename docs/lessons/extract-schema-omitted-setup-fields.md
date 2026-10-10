# A case extract omitted literal setup fields

The [completed negation run](../history/data/px3-negation-complement-carry-20261010-02.md) passed native KVM checks, then its host CSV writer raised `ValueError` because its field list omitted the setup record's `forms`, `widths`, `modes` and `trials`. The retained extraction notice and original runner identify the failure. Corrected schema re-extracted the same archive without another guest.

Keep setup and case fields represented explicitly when records share one CSV schema. A post-guest writer failure remains separate from the guest verdict; never infer complete capture from the terminal pass alone. The separate [printk limit lesson](printk-record-limit-truncates-case-fields.md) owns actual missing raw suffixes, which schema repair cannot fill.
