# WK: committed generic L1 image preparation

Raw: `results/wk-typed-store-image-10cd39cd2/`; [host build/configuration/queue CSV](wk-typed-store-image-10cd39cd2.csv). Generic kernel pin `10cd39cd251082f70f44d975c657c602fa7d43e8` is built from its committed archive into `.build/wk-typed-store-10cd39cd2/image`. The committed archive excludes any uncommitted checkout changes without overwriting another lane. Canonical IR/BTF/images are referenced in place and never copied. Only canonical configuration is copied. LLVM 18 and the existing upstream-global-function pahole build use the usual Kbuild recipes, with 4 jobs. This is a host build, not execution evidence.

State: **building**; queue installed: **False**. Elapsed current host attempt: 0.000s (excluding interruption and any earlier attempt). Actual configuration difference: `{}`. Failure, if any: `none`.

On successful build with unchanged configuration, a request refreshes the sole WK guest after its current baseline and queued single-plugin timing finish. The new source compiler consumes matching descriptor BTF; old numeric bindings, source field tables and verdicts are not replayed across images. The previously published stock/L1 comparison remains distinct; this new image has no KVM verdict yet.

Resumes: 0. Any interrupted attempt's exact partial log and prior state remain under `interrupted-N/`; absence of an exit record establishes neither a compiler refusal nor an OOM cause. The resumed controller runs detached from tool transport, reusing the same committed source/configuration and finished Kbuild objects.

The startup observer confirms the detached builder and sole whole-image controller are alive, canonical configuration has joined unchanged, and the host build is still running. The committed generic `percpu_stores.c` is present; the uncommitted private `u_percpu_store_storage.c` fixture is absent. The verified `600dcfda3` image stays queued until this `10cd39cd2` build succeeds. Compressed detached-launch and startup records retain these observations. An initial zero elapsed field is an unfinished counter, not a completed timing.
