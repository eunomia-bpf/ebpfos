# Export cut maps before guest load (2026-10-04)

The selected cut still referenced 123 older BPF objects whose private
`i_native_calls` map had local ELF/BTF linkage. Libbpf stopped at
`unsupported map linkage static` for 120 of them before checking the code.
`load_cut_set.py` now stages those objects through the existing generic
`normalize_map_exports.py` pass. It leaves source objects intact and records
every staged object in `map-exports.tsv`. The pass changes map symbol and BTF
VAR linkage, and converts section-relative map relocations to map-symbol
relocations; it preserves program instructions and map data. The loader's
`--no-normalize-map-exports` option retains an original-object control.

The pinned 1,031-function selected cut and matching LTO image were unchanged.
All nine four-vCPU KVM batches completed with 872 case begin/end pairs and
guest exit 0. The image SHA-256 is
`efe4690d603f1b272ff2fa2b3499c825f86e9bc0a44ac491d967de91182631bf`;
the frozen loader libbpf SHA-256 is
`a4b7a53989d2d236ba5f45fc6f44c77de1ae4f617d320b75712e380b5f37c092`.

| Pinned cut | BPF compiled | Stock admitted | Static map linkage | Native permission | Invalid map FD | Map ownership | KOperation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original selected objects | 872 | 223 | 120 | 87 | 108 | 0 | 0 |
| Map exports staged | **872** | **223** | **0** | **100** | **130** | **0** | **0** |

All 120 map-linkage first failures advanced to a later barrier; none became
admitted. The newly visible failures include native permission, invalid map
FD, tracepoint relocation, invalid BPF form and pointer errors. Thus this
change moved **0 compiled / 0 admitted / 0 composed** functions while
removing a loader barrier. The latest separate composed route is still 23
substituted / 20 exercised; runtime `D_L` was not rerun. Synthetic-entry
admission is not live execution; arena compatibility isolates components
but does not verify them.

Raw staged-object table, decision table and KVM logs:
`results/u-loader-map-20261004/full/`. The existing map-normalization host
regression also passed under `results/u-loader-map-20261004/host-test/`.
