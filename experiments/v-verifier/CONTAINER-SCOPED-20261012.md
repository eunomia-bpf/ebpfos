# Original container callbacks: scoped lowering

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Checked enclosing-object argument, kernel `f014c2159` / compiler `9595014a7` | Pending WK; all five selected originals emit BPF objects; three rejected rotates retain six contracts | Previously executed generic protocol: 2,048 separate-native pairs, zero differences ([report](CONTAINER-ARGUMENTS-20261012.md)) |

Raw: `results/v-container-scope-20261012/`; [CSV](CONTAINER-SCOPED-20261012.csv). These are host compilation checks, with no new KVM execution. They use WK `wk-20261012T212637Z`'s exact recorded stages and plugin binaries, replacing only the type plugin with the tested container candidate. Source preparation is the earlier scoped five-function extract; it establishes no whole-image inference completeness. The initial attempt used the live newer pass list and failed at the absent `ebpfos-source-loop-progress`; the recorded recipe succeeds. The range callback remains unmodified; propagation still lacks enclosing loop/parent provenance. Original admission remains for WK on an image containing this verifier patch; the currently queued IRQ image predates it. No full run or separate load loop was launched.
