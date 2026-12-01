# WK: committed generic L1 image preparation

Raw: `results/wk-typed-store-image-abcf8e9b6/`; [host build/configuration/queue CSV](wk-typed-store-image-abcf8e9b6.csv). Generic kernel pin `abcf8e9b6474ac9997fc68ea261256926bba0a27` is built from its committed archive into `.build/wk-typed-store-abcf8e9b6/image`. The committed archive excludes any uncommitted checkout changes without overwriting another workstream. Canonical IR/BTF/images are referenced in place and never copied. Only canonical configuration is copied. LLVM 18 and the existing upstream-global-function pahole build use the usual Kbuild recipes, with 4 jobs. This is a host build, not execution evidence.

State: **built**; queue installed: **True**. Elapsed current host attempt: 389.029s (excluding interruption and any earlier attempt). Actual configuration difference: `{}`. Failure, if any: `none`.

On successful build with unchanged configuration, a request refreshes the sole WK guest after its current baseline and queued single-plugin timing finish. The new source compiler consumes matching descriptor BTF; old numeric bindings, source field tables and verdicts are not replayed across images. The previously published stock/L1 comparison remains distinct; this new image has no KVM verdict yet.

Resumes: 0. Any interrupted attempt's exact partial log and prior state remain under `interrupted-N/`; absence of an exit record establishes neither a compiler refusal nor an OOM cause. The resumed controller runs detached from tool transport, reusing the same committed source/configuration and finished Kbuild objects.
