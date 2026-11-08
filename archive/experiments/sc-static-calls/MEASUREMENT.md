# Static and indirect calls: completed graph comparison

| Rule | Functions newly admitted | Structural result | Differential test |
| --- | ---: | --- | --- |
| Paired registration values and nested callback initializers (`6997d0bb`) | 0 in frozen M2 input | Static lowering still moves 53 functions from unavailable bodies to unresolved calls; indirect lowering moves eight (seven to unavailable bodies, one to unverified). | No new execution claim; compiler controls passed. |

The frozen comparison remains 73/21,462, not the current WK headline.
The earlier 4,998 figure was corrected to 53 after following typed fields.
This change retains 226 previously omitted BPF probes; target sets remain open.
Acceptance of subsequent rules uses WK's next full run and closure-complete count.

Raw evidence: `results/sc-registration-effects-20261007.tar.gz`, members
`measurement-static/measurement.json`, `measurement-indirect/measurement.json`,
`measurement-static/outcomes-input.json`, `static-census.json`,
`indirect-census.json`, `field-bindings.json`, `static-controls.log` and
`indirect-controls.log` (under the archive's run directory).
Canonical inputs remain in `/workspaces/canonical/20261006-2d3e88d9f/`.
