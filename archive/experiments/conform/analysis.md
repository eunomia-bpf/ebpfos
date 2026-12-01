# CONFORM cleanup PoC

## Question

Can the approved entry padding, early screens, extra worker settings, loop guards and retired publication paths be removed while preserving source behavior and exact native bindings?

The standard is the current design and CONTRIBUTING.md. This work follows the maintainer's candidate/approval/done records. The implementation changes use the existing compiler and runtime modules. No design document was edited, no second pipeline was added, and no coverage measurement was run.

## Setup

Work used the shared `main` checkout. Reusable inputs are under `/workspaces/conform-inputs`; raw evidence remains under `results/conform-*`. `config.json`, `items.csv` and `results.csv` record the setup, each rule/action and the findings and final verdicts.

The compiler controls use Clang/LLVM/LLD 18.1.3. Registered compiler helpers were invoked through `tests.compiler.run_case`, so their `main()` controls actually ran. Python unit controls use the declared test dependencies. Native preparation controls compare return values, object state, source parameter bindings, calling conventions and payloads, including recursion and aliases.

The native ABI, source-loop, AOT section and exact-binding guests use `/workspaces/conform-inputs/kernel/arch/x86/boot/bzImage`. Its recorded identity is Linux 7.1.8+, Clang/LLD 18.1.3, build `#15` from 2026-10-30 07:17:53 UTC. This prepared image contains the binding changes and other shared edits from build time. It is **not** a clean build of the final published kernel commit. The current verifier object also builds successfully.

Operations controls use the prepared images and modules under `/workspaces/v-inputs/operations-entry-20261027` and `/workspaces/v-inputs/composition-20261028`, with controllers rebuilt from the current shared code. Guests use KVM, the shared guest runner, four virtual CPUs and 2 GiB RAM. Their actual image, command and kernel output are retained with each run.

## Results

| Approved items | Resulting behavior | Focused evidence |
|---|---|---|
| CONFORM-042 | Archive parsing no longer waits for guest-sized memory or writes its associated memory snapshot. Parsing, recipe recovery and failure records remain. | Existing archive-source unit controls pass: `results/conform-archive-wait/focused-final.log`. This is a host reader change. |
| CONFORM-031–035 | Remove forced LLD workers, pahole build jobs and closure-reader workers. Caller settings remain. Pahole encoding retains `-j1`, as the maintainer required. | Shell syntax and Python parsing pass: `results/conform-worker-limits/focused-final.log`. No throughput or new full-build reproducibility claim. |
| CONFORM-027/038 | AOT preparation adds no universal entry NOP. The identity link preserves original function bytes and adds no synthetic kprobe exclusion. Original source padding and original blacklist records remain inputs. | Section/link controls pass. Actual output from the changed section pass executes successfully in KVM: `results/conform-entry-cleanup/kvm-final/`. Before/after ELF evidence is in `results/conform-reservation-diagnostics/`. |
| CONFORM-001/004/011 | Native source preparation retains source addresses and real ABIs without creating padding or reservation tables. Unreserved functions can produce native versions. Retire `native_epoch --reserve` and the unused reservation archive wrapper. | Native-entry, version, alias and source-build controls pass in `results/conform-native-padding/focused-final.log`; convention/IPO controls pass in `convention-final.log`. Original and prepared returns and object state match in `kvm-post-restart/`. |
| CONFORM-028/039 | Retire preflight consumers and the loop-budget/continuation/iterator passes, their registrations and obsolete tests. Current command controls use the existing ABI audit command. | Driver and copied-source controls pass in `results/conform-obsolete-routes/focused-final.log`. The retained loop pipeline also passes the source-loop KVM comparison below. |
| CONFORM-040 | Remove added halving, early-exit, finite-call and scalar-pair counters/guards. Preserve source predicates and source-equivalent exact-count, unrolling and shift normalizations. | Host controls pass in `results/conform-loop-cleanup/{focused-final,unit-final,finite-call-final}.log`. Native and BPF effects match in `shift-final/kvm/`. |
| CONFORM-006/013/041 | Retire the separate L3 cgroup publisher, old L3 controls and the scalar cgroup controller. Keep the shared kernel-rule API, global operations transactions and scalar compiler/proof fixtures. | Current C controllers compile. Global, reserved-owner and mixed operations controls pass in `results/conform-cgroup-cleanup/{operations-final,composition-final}.log`. |
| CONFORM-037 | Generated aliases retain the exact native target through a BTF declaration tag. Literal flavor separators, trailing underscores and occupied local names no longer cause a spelling refusal. Existing definitions, prototypes, parameter scopes, other annotations and unmarked user flavors remain. | Current namespace/literal/collision controls pass in `results/conform-literal-binding/host-final.log`; the verifier object builds. Real native call and address relocation pass in `kvm-publish/`; the ambiguous untagged control fails to load. |

The exact-binding guest uses the real `__fentry__` symbol. It checks a call and compares a relocated function address with the guest's actual symbol address. The programs load into the **trusted** tier. This establishes focused binding behavior, not static verification. The tests also exposed an LLVM annotation-array cast crash; reading the raw metadata operands fixes it, and the current tagged-source regression runs without requiring an old baseline binary.

Retained historical entry-site tests now supply their original padding and reservation data explicitly. They test consumption of an existing site; production preparation no longer manufactures one. Actual ABI mismatches and payload-preservation checks remain.

CONFORM-043 was rejected. The maintainer confirmed that CONTRIBUTING.md still requires available memory for kernel links, full compilation, census and KVM guests. The shared guest wait was not changed.

## Publication and coordination

| Change | Published commit |
|---|---|
| Archive wait | `7d142647aec7e5f59274788f78884fa4a40ab782` |
| Worker settings | `c455cda6b48ff113e10b6ee4e03ea5570db50ff3` |
| AOT padding | `3c80d5f058eebb97c8f304a5b3cf1fa580373d94` |
| Loop guards | `5ba50ce1c97943720daf8dd6df0c529fce055cdb` |
| Native entries and ABI recovery | `fd1cd718d193b9b5e76fa51346f8928098c811a5` |
| Obsolete compiler routes | `9f12c5b0ca1d14f6854e63e7c0b0c65543e17c14` |
| Cgroup publisher | `b4d831d9acf91769a5e8e9ce24f461481df80a9d` |
| Exact binding, kernel | `e8aee8e8e3899033ae6b44ba22796cce543f1691` |
| Exact binding, parent | `1ba72ef9ddf6ccaf9e19e2bada85fdf0af7370c8` |

The kernel commit was pushed before the parent gitlink. Native binding builds on the shared collision-name work already present in the tree. Existing section placement/capture work was preserved.

The preflight producers were already retired by the compiler workstream in `4f533ca2b4`; CONFORM completed their remaining consumers. The final tracked AOT link was already being cleaned by SECTION; CONFORM removed the padding assignment and retired the untracked blanket-reservation draft. ONECODE updated the shared map for the removed modules. Those contributions were not recreated as parallel tools.

CLEANUP owns the delegated admission/pipeline consolidation. Its published changes are recorded in `items.csv` and the shared done record; see [its report](../cleanup/analysis.md). The missing-input and unwritable-output backend diagnostics in this experiment were findings supplied to that workstream, not a second decision chain. Duplicate-module work remained with ONECODE.

## Limits

These are focused compiler, linker, ABI and execution controls. They are not a proof for arbitrary Linux bodies, every binding or every concurrent lifetime. No whole-image admission or coverage result is asserted. The AOT section guest executes native output from the changed pass; it does not boot a complete AOT kernel. The identity-link check does not execute kprobe registration. The complete L6 rule-controller run was not repeated; its retained direct rejection controls were compiled.

Raw setup failures are kept. These include a helper invocation that ran no controls, an unsuitable retained baseline, and an initial relocation fixture whose root lacked a loadable program section. Only the completed checks listed above support the results.

The storage fault and later loss of scratch state interrupted queued/full test attempts. Missing pytest and Clang development headers were restored for recovery. Those attempts are not reported as passes. Under the maintainer's final rule, CONFORM cancelled its queued full run, used focused unit and applicable KVM tests before publication, and left the hourly full suite to the maintainer.

## Conclusion

The approved CONFORM changes are published and their focused checks pass. They remove the identified padding, policy waits/caps, extra loop checks and superseded publisher/compiler paths while preserving the tested source behavior and native bindings. The exact-name mechanism runs during compilation and loading, with no new ordinary-call check or wrapper. Rejected and delegated work is recorded separately. Central integration testing remains with the maintainer.
