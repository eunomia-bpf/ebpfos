# Whole-component normal verification and execution tiers

This experiment answers RQ2 and RQ5: how much of each actual upstream package
passes the stock verifier, and whether a replacement and rollback execute
those programs in the verified tier. It follows the Native and AOT retirement
regressions. Kernel, image, Native baseline and verifier budgets stay frozen.

The existing loader defaults to trusted loads for every publication, even
when the manifest says verified. The explicit experiment option
`image-link --load-verified-tiers` requests normal verification for manifest
verified/auto entries, keeping the existing trusted retry and its refusal
receipt. The shared network runner forwards it only when explicitly requested.
Normal loads use the same target binding and BTF stack path as verify-only;
trusted entries keep their prior path. No standalone checker runs in the
publication path, and no pipeline or image-build command selects this option.
This is a host loader mode for the coordinator08:02 experiment, not a new
admission gate. The actual kernel-returned execution_tier, context flags,
program IDs, publication and restoration receipts determine the result.

## Current inputs and limits

Native2470 and AOT2395 ext4 runtime bytes are restored from Git on will, each
842 entries. The earlier assertion that retained virtio-net had only metadata
was incorrect: its per-file Git transport includes the actual compressed
runtime objects. Job1289/trial1795513030836073198 restores101 entries and205
runtime files using the existing restoration tool, missing0 and transport
source-size differences0. It copies already-gzipped object bytes unchanged
and decompresses only files originally stored as plain text. image.tsv joins
entry metadata to those actual merged load objects; originals are retained.
No codegen, linking, producer or image build runs. The earlier unsupported
missing-runtime conclusion is replaced by this actual transport result.

retained-virtio-restore/ records every copy and remaining reference:59 unique
producer IRs and94 separate constant-pool intermediates are absent (195
entry-reference rows). They are not among the205 runtime files; they remain
missing for source/effect inspection rather than being silently discarded.
The runtime map points at merged load objects, not those unavailable producer
intermediates. Config/commands now point at the restored runtime transport.

The inputs-restored marker and both frozen boot executables have arrived.
Normal census execution remains after Native/AOT retirement; their historical
map_create version and capture bpftool are still missing. Producer work waits
for the full restored marker. No normal-verifier share or mixed-tier guest
success is claimed yet. Config.json records the
existing log15/6144MiB/4vCPU/4worker/60CPU-second/512-entry census settings.
Incomplete loads remain a separate population from stock verifier refusals.

| Step | Result |
|---|---|
| Data and run ordering | prepared |
| Explicit host loader mode | host build1273 rc0;144 controls1274 pass; guest validation pending |
| Normal-verifier counts and classes | no guest result yet |
| Verified-tier replacement and rollback | no guest result yet |

Only selected component versions and host/workload tools may be built;
image CC/LD/AR remain0/0/0. Report host compilation separately. Retain program
references and the callback witness for the ext4 replacement arm. A verified
label does not supply the loader-side composition or escaped-address drain
premises, which remain independent report-only obligations.

Host1273 rebuilds only image-link (one C object/link plus existing userspace libbpf make); image CC/LD/AR0/0/0, host compilation nonzero.1274 passes144 controls, including default/explicit command forwarding and shell syntax. These are preparation results and establish no kernel verification or publication outcome.

The existing tools.aot.prepare now offers --files PACKAGE/files.json --census CENSUS/diagnostics.json --output TIERED_PACKAGE. It changes only plan tier requests, preserving every runtime file and all binding columns. The full object/program/target tuple supplies census correspondence; aliases of the same program request verified only when all have recorded verified rows. Refused, incomplete and absent records remain individually reported in tier-requests.csv and request trusted loading. This is data preparation, not an extra verifier or refusal. The explicit loader mode still asks the stock verifier again and records any trusted retry.

Host control1275 stopped at the existing10s child wait while its100 fdatasync calls used the shared persistent volume during restoration. Its ready record and partial writes remain in results/loader-obligations/census-tier-controls-20261124. The regenerable host-only file fixture now uses node scratch; ready/write/completion evidence remains under results. The guest I/O phase and all frozen settings are unchanged. This is a host control I/O timeout, not a guest/verifier verdict.

Node-scratch repeat1276 also reached its10s host wait after42 completed fdatasync calls. Host controls now exercise one round of ten original inodes/writes, which covers the FD/barrier behavior without rerunning the100-I/O guest workload. The actual guest default remains ten rounds/100 triggers and its11x30s segments are unchanged. Raw failed controls1275/1276 remain; neither is a kernel or verifier verdict.

Focused host1277 passes145/145, including census object/program/target correspondence, unchanged runtime maps/binding columns, ten kept inodes and the post-loader barrier. This final host population replaces the earlier144 controls; repeated runs are not extra behaviors. No kernel normal-load or replacement/rollback result has arrived.

The explicit verified request also clears any pre-existing trusted bit in program flags before the stock load; all other flags stay unchanged. Tiered file maps retain references to the original optional entries/catalog metadata for later capture, alongside all original runtime inputs. Source metadata and runtime object bytes are reused, not recompiled or copied into another build.

After the final flag/metadata change,1278 builds the host loader successfully and1279 passes the same145 controls. Four exact census commands pass argument dry-run; virtio maps are explicitly absent in those previews. No image target runs and no new verified share or guest execution is claimed.
