# U: retain field authority in WK loader refresh

Raw: `results/u-percpu-xadd-20261011/`. [Library identities and host controls](percpu-xadd-loader-20261011.csv). The [executed source control](percpu-xadd-20261011.md) found canonical prebuilt libbpf silently dropping the new load options: the callback produced seven fields but the global rejected at instruction 48. Matching-source libbpf admits the independently checked global (128 instructions), with 1,024 native matches. No new KVM execution or whole-image verdict in this transport step.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| L1 refresh builds and selects libbpf from its committed source archive; stock keeps its canonical library | WK pending; this fixes the observed pre-load field-table loss | Existing 1,024 paired GS XADD records; four focused host selection tests pass |

The fixture-free 3fde97bea library is built; both it and the executed control library export the field-access transport, absent in the canonical prebuilt archive. Image identity includes the selected archive hash. Missing L1 libraries cannot silently fall back; explicit archive overrides remain available. The image build predates the added builder command, so this step separately builds and records its matching library before WK's image handoff. The fixture-free image is now built and queued; no additional full-image run was launched. Future preparations do it before image build. Raw compressed logs remain. Annotations +0 (total 1).
