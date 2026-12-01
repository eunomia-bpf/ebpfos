# AUDIT-007: current ownership without historical coverage copies

## Question

Can current failures reach standing workstreams without sending agents to retired workstream names or treating old schedule totals as current coverage?

## Setup

Changed only the existing `running_coverage.owner` function, corresponding expectations in its existing fixture tests, and the L2/A1/A2/A3c summaries in `docs/implementation.md`. Other workstreams' pending schedule edits are preserved through the existing explicit-row commit helper. Historical experiment reports are unchanged.

The attribution unit tests use fixture records. They do not run a measurement or publish coverage. A real four-CPU, 2048-MiB KVM guest boots the retained Linux 7.1.8 image at `/workspaces/IMAGE-inputs/01-minimal-dynamic-matched/native.bzImage`. It imports the actual changed attribution module and its existing dependencies, using the retained Python runtime at `/workspaces/v-inputs/component-epoch-20261028/python-runtime.tar.gz`. The guest checks compiler, verifier, native variadic ABI, kernel-fault, compiler-timeout and preparation routing. Input script: `/workspaces/AUDIT-inputs/build/audit007-guest.py`. Raw output: `results/audit-007/`.

## Results

| Control | Result |
|---|---|
| Existing attribution fixture tests | 11 passed |
| Changed attribution in real KVM | All checked routes name current standing workstreams |
| Schedule summaries | Historical coverage copies removed from L2/A1/A2/A3c; links to original reports retained |

Compiler failures now go to COMPILER. Verifier, native variadic ABI and kernel-fault failures go to VERIFIER. Image preparation and other image integration failures go to IMAGE. This preserves the existing classification decisions and changes their named recipients only.

## Limits

No denominator, cause classification, tier, coverage value, measurement command or execution claim changes. No coverage command was run. Historical results remain in their existing reports; the current schedule points to MEASURE for current coverage. This patch updates the reviewed rows and attribution helper, not every occurrence of an old workstream name in historical records.

## Conclusion

AUDIT-007's active failure routing uses standing workstreams, and the reviewed schedule summaries stop duplicating historical coverage. Focused unit and real KVM controls pass.
