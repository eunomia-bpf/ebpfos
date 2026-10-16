# Cached build logs retain their original producer argv

The scheduler's P9-restored types.so build log records the source path under the concurrent BusyBox055349Z snapshot, not the scheduler055459Z snapshot. Both are523bda0f7 sources. A diagnostic that replaces only the current scheduler path silently compiles the old source and then receives opt's unknown-pass refusal. [Exact source operand and return codes](cached-origin.csv).

Replace the actual unique btf_type_pass.cpp operand when replaying a cached producer command, using the intended frozen source and header inputs; do not rewrite a restored old log as if its producer executed now. The corrected compiler build succeeds and its real global binding replay is pending. Initial build/unknown-pass logs remain compressed at `results/wk-sched-compiler-refresh-20261016T055459Z/catalog-bindings-repair/cached-origin-build.log.gz` and `cached-origin-catalog-binding.log.gz`. There is no new compiler/KVM admission or timing claim.
