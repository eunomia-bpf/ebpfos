# WK: committed generic L1 image preparation

Raw: `results/wk-typed-store-image-5c4c21634/`; [host build/configuration/queue CSV](wk-typed-store-image-5c4c21634.csv). Generic kernel pin `5c4c21634d1ffa08f7a95049ca292a6b5ef2c42d` is built from its committed archive into `.build/wk-typed-store-5c4c21634/image`. The committed archive excludes any uncommitted checkout changes without overwriting another workstream. Canonical IR/BTF/images are referenced in place and never copied. Only canonical configuration is copied. LLVM 18 and the existing upstream-global-function pahole build use the usual Kbuild recipes, with 4 jobs. This is a host build, not execution evidence.

State: **built**; queue installed: **True**. Elapsed current host attempt: 395.791s (excluding interruption and any earlier attempt). Actual configuration difference: `{}`. Failure, if any: `none`.

On successful build with unchanged configuration, a request refreshes the sole WK guest after its current baseline and queued single-plugin timing finish. The new source compiler consumes matching descriptor BTF; old numeric bindings, source field tables and verdicts are not replayed across images. The previously published stock/L1 comparison remains distinct; this new image has no KVM verdict yet.

Resumes: 0. Any interrupted attempt's exact partial log and prior state remain under `interrupted-N/`; absence of an exit record establishes neither a compiler refusal nor an OOM cause. The resumed controller runs detached from tool transport, reusing the same committed source/configuration and finished Kbuild objects.
