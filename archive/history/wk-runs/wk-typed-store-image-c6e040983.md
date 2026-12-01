# WK: committed generic L1 image preparation

Raw: `results/wk-typed-store-image-c6e040983/`; [host build/configuration/queue CSV](wk-typed-store-image-c6e040983.csv). Generic kernel pin `c6e040983ae7445c41a843e78d60922802e74cea` is built from its committed archive into `.build/wk-typed-store-c6e040983/image`. The committed archive excludes any uncommitted checkout changes without overwriting another workstream. Canonical IR/BTF/images are referenced in place and never copied. Only canonical configuration is copied. LLVM 18 and the existing upstream-global-function pahole build use the usual Kbuild recipes, with 4 jobs. This is a host build, not execution evidence.

State: **built**; queue installed: **True**. Elapsed current host attempt: 403.880s (excluding interruption and any earlier attempt). Actual configuration difference: `{}`. Failure, if any: `none`.

On successful build with unchanged configuration, a request refreshes the sole WK guest after its current baseline and queued single-plugin timing finish. The new source compiler consumes matching descriptor BTF; old numeric bindings, source field tables and verdicts are not replayed across images. The previously published stock/L1 comparison remains distinct; this preparation supplies no whole-image verdict. Subsequent [focused KVM qualification controls](../../archive/experiments/u-imports/canonical-qualification-20261011.md) check the actual source tags without a private metadata fixture.

Resumes: 0. Any interrupted attempt's exact partial log and prior state remain under `interrupted-N/`; absence of an exit record establishes neither a compiler refusal nor an OOM cause. The resumed controller runs detached from tool transport, reusing the same committed source/configuration and finished Kbuild objects.
