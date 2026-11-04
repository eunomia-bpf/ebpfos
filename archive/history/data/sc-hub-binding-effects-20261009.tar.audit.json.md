# Hub effects: saved archive audit metadata

Raw: `results/sc-hub-binding-effects-20261009.tar.audit.json`. [Original key data](sc-hub-binding-effects-20261009.tar.audit.json.001.csv); [complete saved metadata and previous technical narrative](sc-hub-binding-effects-20261009.tar.audit.json.inspection.csv).

| Record | Functions newly admitted | Differential test |
| --- | --- | --- |
| Archive integrity metadata | None established by metadata | No KVM execution in this record |

## Current result and open problems

Saved metadata reports archive digest, member-hash verification and gzip CRC verification. Those checks describe the archived bytes and do not establish compiler success, stock admission or native/BPF workload equivalence. The archive has its separate [analysis](sc-hub-binding-effects-20261009.tar.gz.md); this maintenance does not rerun its producer audit.

No invocation/output beyond the saved fields is inferred. The preserved earlier inspection statements remain historical observations, not additional experiments. This review created no run and copied no canonical IR/BTF/image.

## Retention

Raw removed after this analysis and every linked CSV were pushed (commit `eba51e22`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
