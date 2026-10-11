# WK: committed generic L1 image preparation

Raw: `results/wk-typed-store-image-e87ba7d05/`; [host build/configuration/queue CSV](wk-typed-store-image-e87ba7d05.csv). Generic kernel pin `e87ba7d05ee5abef69ca792f3fc2f0c737dc11ec` is built from its committed archive into `.build/wk-typed-store-e87ba7d05/image`. The committed archive excludes any uncommitted checkout changes without overwriting another lane. Canonical IR/BTF/images are referenced in place and never copied. Only canonical configuration is copied. LLVM 18 and the existing upstream-global-function pahole build use the usual Kbuild recipes, with 4 jobs. This is a host build, not execution evidence.

State: **built**; queue installed: **True**. Elapsed current host attempt: 397.502s (excluding interruption and any earlier attempt). Actual configuration difference: `{}`. Failure, if any: `none`.

On successful build with unchanged configuration, a request refreshes the sole WK guest after its current baseline and queued single-plugin timing finish. The new source compiler consumes matching descriptor BTF; old numeric bindings, source field tables and verdicts are not replayed across images. The previously published stock/L1 comparison remains distinct; this new image has no KVM verdict yet.

Resumes: 0. Any interrupted attempt's exact partial log and prior state remain under `interrupted-N/`; absence of an exit record establishes neither a compiler refusal nor an OOM cause. The resumed controller runs detached from tool transport, reusing the same committed source/configuration and finished Kbuild objects.

Independent host readback confirms both actual final image/BTF hashes match the queued build, canonical configuration is unchanged, and the completed build log has a valid gzip footer. Three source budget constants match stock: 1,000,000 processed instructions, 512-byte BPF stack, and 4,096 base instructions. No private memory-control fixture symbols occur in the generated ELF. `image-readback.json.gz`, compressed actual symbols/configuration, the build console and readback recipe retain these checks. This is no guest boot or L1 verifier verdict; the sole controller refreshes after the current whole-image run completes and passes its audit.

The actual completed ELF contains the sixteen previously registered operations, four new locked AND/OR byte/word operations six visible selector-read operations (CS/SS/DS/ES/FS/GS), and eight GS arithmetic operations (ADD/SUB/INC/DEC, 32/64-bit). `descriptor-symbols.json.gz` and compressed full symbols retain this host observation; no guest boot or verifier admission is claimed.

The retained initial startup record predates completion: its zero elapsed state is not the completed build clock above. The detached launch and actual committed-source observation remain compressed alongside the completed build. The private store fixture is absent from the archived source.

Startup also retains the corrected submodule-ref observation: the attempted parent `origin/main` lookup failed, while the actual `origin/ebpfos/v7.1.8` already contained this kernel pin. `kernel-ref-readback.json.gz` retains both outcomes; no kernel or parent gitlink was modified by WK. The initial pending 7b676bf60 request was superseded only after this complete build succeeded.
