# Checked ordinary native calls, October 29

The generic verifier rule moves **4 functions from trusted to verified** in the complete selected native-call permission class. Fresh compilation emitted all 30 components. All objects were freshly compiled for this class; both matched KVM kernels load those same objects.

| Selected class load tiers | Before | After |
|---|---:|---:|
| Verified components | 0 | 4 |
| Trusted components | 30 | 26 |
| Native components | 0 | 0 |
| Distinct verified member functions | 0 | 4 |
| Distinct trusted member functions | 36 | 32 |

The gained functions are `arch_thaw_secondary_cpus_end`, `native_cpu_disable`, `tick_resume`, `tlb_remove_table_sync_rcu`. There are no losses in this class. These are class counts, not a whole-image or weakest-copy gain: copies outside this class were not measured. Native callees remain separate counted trust dependencies. The remaining 26 components reject for missing complete native memory contracts and load in the trusted tier. [Runs](runs.csv), [functions](functions.csv), [remaining class](class-order.csv).

An administrator-loaded source component may call an ordinary native function with a complete memory interface provided by the native kernel BTF. Zero-input scalar/void calls have a trivial explicit interface. Other providers must declare `native:memory_contract`; their prototype and annotations must describe the memory requirements and satisfy the checker's preservation assumptions. The caller cannot supply this declaration. Arguments, scalar extension, records, bounds and results reuse the existing typed-callback checker. Prototype-only pointer results stay nullable and untrusted. Registered kfuncs keep their hook/filter permissions. Modeled references, locks, RCU, IRQ and preemption resources require registered effect contracts, including effects through implicit current-task or global arguments. The verifier records C/D use against each calling function. Native body safety, preservation of its contract, progress and source context discipline remain mixed-tier assumptions.

The discarded prototype-only diagnostic admitted one stack byte to a native reader requiring two. It was load-only and never executed; raw admission remains under `fixture-after-retry2/`. The final paired boundary runs pass, including buffer extent, forged caller-tag, ownership, implicit reference consumption, implicit RCU release, hook/filter and ordinary-program controls. Accepted fixture outputs agree with their native oracle. The pre-resource probe did not boot because available memory was below the required minimum; it supplies no admission evidence. [Control extract](controls.csv), [all KVM attempts](attempts.csv).

In separate real KVM boots, the unchanged Linux `tlb_remove_table_sync_rcu` body publishes through the production entry link, waits for an actual RCU reader, and restores. The skip control observes the active reader; original, verified and restored calls observe that it finished. Its `synchronize_rcu` callee remains native. These bounded observations do not prove every execution. The existing fourteen-case indirect-call regression and its JIT instruction checks pass. No runtime check, wrapper, private verifier, interpreter, JIT or code cache is added.

The matched kernel source is `765d0570f91dbc992406fa83b8534f383e6f3583` plus this rule for the candidate, using one retained build directory and the W2 small census configuration (Os, full LTO). The earlier broad O2 build failed a native liveness frame warning and was replaced. `CONFIG_FRAME_WARN=4096` is a host compiler warning setting, not a raised verifier budget. The compiler recipe and actual recorded tool identities are retained in `results/verify2-native-calls/{class-compile-config,compiler-identities,tool-versions}.json`; these include the repository's modified code generator and native packager, with Ubuntu clang/opt 18.1.3. Concurrent kernel changes outside this paired source are not claimed as KVM-tested by this experiment.

Full `make test` passes: `results/verify2-native-calls/make-test-land-exit.json`. The compiler suite passes 361 cases and marks 198 unsupported; unsupported cases are not executed experiments. Earlier full-run failures and focused successful retries remain visible. All raw output is under `results/verify2-native-calls/`, including `boundary-before/`, `boundary-after/`, `class-before/`, `class-after-resources/`, `linux-final/` and `callx-final/`. The experiment configuration links its image hashes, source recipe and receipts. No full-image headline is changed.
