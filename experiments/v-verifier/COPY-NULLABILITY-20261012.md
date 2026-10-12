# Copy nullability

Raw: `results/v-copy-nullability-20261012/`; [key CSV](COPY-NULLABILITY-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Carry U’s checked nonnull facts with buffer size/read-only and register roles | 0 in WK’s two-hub scope; containing full run pending | 2,048/2,048 separate-native pairs; 26 role controls plus original source call |
| Preserve the terminal nullable trusted-argument diagnostic | 0; reporting repair | Two host controls and exact real-KVM receipt replay |

U’s complete-source analysis infers two buffers for object-only callers and zero when valid zero-length NULL calls remain. Size pairs and instructions are preserved; optimizer hints add no fact, nullable callers keep separate variants, and scalar user addresses receive no pointer authority. Core interfaces remain open; no fabricated annotations.

The old nofault `no_diagnostic` is `Possibly NULL pointer passed to trusted arg0` at instruction 36 on image `5685a9928bbe`: 20,094 bytes in an unsaturated 8 MiB log. [Completed WK scope/CSV](../../docs/history/wk-runs/wk-hubs-20261012T160334333948Z.md) on U’s `537ff7025036` image makes four fresh KVM loads. Its nofault entry reaches 8,193-jump complexity with a capped 64 MiB log; the named body remains **unmeasured**. User-copy emission still refuses unbound `runtime_ptr_USER_PTR_MAX`; its emitted REP role rejects `R1 type=scalar expected=fp`. Two established dependencies admit, neither hub gains admission. Changed guest context prevents isolated-rule attribution. Differential tests execute mapped copies, overlap, misalignment and zero size; no original-hub or hardware-fault execution claim.

The [first scope/CSV](../../docs/history/wk-runs/wk-hubs-20261012T155748862582Z.md) had no measurement because its companion libbpf path was absent. Retry uses the retained build-tool archive through `EBPFOS_LIBBPF_ARCHIVE`; seven SDK source/header files match kernel `c51102437` and its L1 field-access API is present. Build commands and archive identity are retained; no SDK rebuild or canonical input copy.

Publication readback removes an accidentally committed concurrent U plan row before push and preserves it unstaged; `publication-readback.json.gz` retains both diffs.
