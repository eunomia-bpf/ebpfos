# A tar file object did not retain the caller's input name

An audit recorder cannot identify the input archive from a name property that is empty when the archive is opened through a file object. Correct verdict calculations can coexist with a failed member comparison if its instrumentation records no members.

## What happened

The 2026-10-10 [stream-audit change](https://github.com/eunomia-bpf/ebpfos/commit/0f5025eba635b6da2fa5e5cbf1ee5c1dc1461f21) published the [comparison analysis and CSV](../history/wk-runs/wk-20261010T132432Z-stream-audit-control.md). Its first streaming arm reproduced the full audit and named deltas, but its member recorder keyed on `TarFile.name`, empty when a file object was supplied. It captured zero member hashes and failed the member comparison. Raw `results/wk-20261010T132432Z/stream-audit-control/` retains `first-result-candidate.json.gz`, `first-members-candidate.json.gz`, `first-control.py.gz` and `first-comparison-console.log.gz`. That first clock is diagnostic, not the successful comparison time.

The corrected recorder tracks the actual input passed to `tarfile.open`. Rerunning the streaming host arm matches every one of 42,069 actual members and both complete audit dictionaries. No compiler or new KVM call occurs, and no production verdict or failure is suppressed. [Same report/CSV](../history/wk-runs/wk-20261010T132432Z-stream-audit-control.md).

## Root cause

Instrumentation relied on an archive object's optional descriptive name instead of the actual input selected by the caller. The retained zero-member record and corrected comparison establish this host reporting defect; they do not show an empty archive, failed BPF load or incorrect closure calculation.

## Options and trade-offs

Passing the actual input context into the recorder adds a small orchestration dependency and preserves attribution across path and stream readers. Restricting audits to path-opening would avoid this property mismatch but obstruct bounded streaming; inventing a fallback label could merge different inputs. Ignoring the empty capture would hide the failed completeness comparison. Linux behavior, stock-verifier acceptance and product runtime speed are unchanged. [Design Measurement/P9](../../docs/design.md) requires accurate retained-record attribution, while host rerun clocks remain separate from compiler progress.

## Decision and rule location

The corrected comparison source is retained in the report's raw control path and documented in [its analysis](../history/wk-runs/wk-20261010T132432Z-stream-audit-control.md). This fixes the observed recorder, adds no product identity gate and leaves production verdicts unchanged. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns reporting of failed and successful attempts.

## Notice it early

Exercise the recorder through the same file-object opening path as production. Require actual member counts and input attribution, rather than assuming an object's optional name is populated. Inspect a zero-member comparison even when the higher-level audit dictionaries match.

## Related lessons

[Retained decoded archives](archive-audit-retained-whole-decoded-inputs.md), [sequential tar text adapter](streaming-tar-text-wrapper.md), [archive-root versus filesystem path](retained-archive-layout.md#archive-member-root-versus-filesystem-path), [guest output attribution](interleaved-serial-records.md).
