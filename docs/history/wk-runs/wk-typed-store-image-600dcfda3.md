# WK: committed generic L1 image preparation

Raw: `results/wk-typed-store-image-600dcfda3/`; [host build/configuration/queue CSV](wk-typed-store-image-600dcfda3.csv). Generic kernel pin `600dcfda3920f15e21c054bc16efd3250a697cef` is built from its committed archive into `.build/wk-typed-store-600dcfda3/image`. The committed archive excludes any uncommitted checkout changes without overwriting another lane. Canonical IR/BTF/images are referenced in place and never copied. Only canonical configuration is copied. LLVM 18 and the existing upstream-global-function pahole build use the usual Kbuild recipes, with 4 jobs. This is a host build, not execution evidence.

State: **built**; queue installed: **True**. Elapsed current host attempt: 389.872s (excluding interruption and any earlier attempt). Actual configuration difference: `{}`. Failure, if any: `none`.

On successful build with unchanged configuration, a request refreshes the sole WK guest after its current baseline and queued single-plugin timing finish. The new source compiler consumes matching descriptor BTF; old numeric bindings, source field tables and verdicts are not replayed across images. The previously published stock/L1 comparison remains distinct; this new image has no KVM verdict yet.

Resumes: 0. Any interrupted attempt's exact partial log and prior state remain under `interrupted-N/`; absence of an exit record establishes neither a compiler refusal nor an OOM cause. The resumed controller runs detached from tool transport, reusing the same committed source/configuration and finished Kbuild objects.

Independent host readback confirms both actual final image/BTF hashes match the queued build, canonical configuration is unchanged, and the completed build log has a valid gzip footer. Three source budget constants match stock: 1,000,000 processed instructions, 512-byte BPF stack, and 4,096 base instructions. No private memory-control fixture symbols occur in the generated ELF. `image-readback.json.gz`, compressed actual symbols/configuration, the build console and readback recipe retain these checks. This is no guest boot or L1 verifier verdict; the sole controller refreshes after the current baseline and queued single-plugin timing publication.

The actual completed ELF contains all four new original-per-CPU read symbols (8/16/32/64 bits) and both cache-control and both FS-base read operation symbols. `descriptor-symbols.json.gz` and compressed full symbols retain this host observation; no guest boot or verifier admission is claimed.

The retained detached startup record predates this completion. Its observer saw the unchanged configuration and the previous `675d31bd1` queue while building; successful completion atomically replaced that queue with `600dcfda3`. The later committed GS-store change `10cd39cd2` is absent from this pin and gets no compilation or admission credit from this image. These identities describe the host build, not a guest verifier result.
