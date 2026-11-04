# Component rules retain their actual Native providers

Question: can the component library prepare one cgroup rule containing Core
and module callables, then repeat the binding after pinning and reopening,
without confusing their Native BTF scopes?

Setup: Linux 7.1.8, the retained LINK configuration and Clang/LLVM 18.1.3.
The existing compiler driver and component packager combine the existing scalar
syscall diagnostic with the existing module-method source fixture. The syscall
input uses the real kernel register-frame type through the retained Native
frontend and lowering recipe. These are diagnostic bodies, not replacements
compiled from the original Linux syscall implementation. The config records
inputs, compiler commands, prepared kernel and raw evidence.

The module library and image publisher used different preparation paths. The
image publisher already emitted scoped function records. The library discarded
module scope when preparing cgroup targets, resolving every name against Core.
It also qualified a real inherited Core entry under the supplied module during
loading. The baseline fails loading with the false function-address lookup;
with that load-context defect corrected, publication still fails looking for
module methods in Core. Both failures remain in the raw output.

The existing callable preparation now resolves inherited Core entries as well
as table-only callables. Its existing load-context callback supplies the actual
Core FUNC context. The cgroup branch uses each loaded program's retained Native
BTF object ID and the existing scoped rule records. A reopened program retains
that same information. The shared BTF loader opens the actual object ID; it does
not search for a replacement module by name. The name of the opened Core object
only distinguishes it from split BTF. The original named-load helper uses this
same implementation. No second loader or publication pipeline is introduced.

| Focused control | Result | Raw evidence |
|---|---|---|
| Earlier component loader | False Core-under-module lookup failure reproduced | `results/autobind-l9/component-scopes-baseline-kvm` |
| Correct load context, earlier cgroup publisher | Verified loading succeeds; binding fails with `ENOENT` | `results/autobind-l9/component-scopes-publication-before-kvm` |
| Actual provider identity and equal module ordinals | Pass, including failed-preparation cleanup | `results/autobind-l9/component-scopes-intake/passed-final-unit.log` |
| Mixed Core/module component | Verified loading and cgroup publication pass | `results/autobind-l9/component-scopes-passed-kvm/module_rules` |
| Selected syscall, independent Native peer and detach | Pass | Same guest |
| Reopened pins and rule-owned module lifetime | Pass after dropping pins and the userspace version owner | `results/autobind-l9/component-scopes-lifetime-kvm` |
| Linux Source worker callback, distinct module storage and Core profiler tables | Existing focused regressions pass | `results/autobind-l9/component-scopes-passed-kvm` |

The lifetime control binds a reopened version, removes its pins, closes its
userspace owner and confirms that the active rule prevents target-module
removal. The selected syscall continues to execute; its independent cgroup
peer stays Native. Detach restores Native behavior, and the normal guest
cleanup removes the modules.

Initial fixture failures are retained separately. A scalar argument cannot
stand in for Linux's register-frame pointer merely because the body ignores
it: the verifier rejected that synthetic contract. The corrected input uses
the existing complete Native-context recipe. Linking inputs built with different
`wchar_size` flags also failed; recompiling the existing scalar module fixture
with the matching flag resolves that setup error. Neither failure is counted
as Native fallback. The first strict build also caught use of an unavailable
libbpf query; the final code uses the existing object-info API.

Limits: module methods are prepared and retained with the syscall root, but
this test does not dispatch through private module text. No such mapping is
introduced. The real Linux workqueue regression runs trusted eBPF after its
recorded verifier rejection; the new scalar component itself is verified.
These controls do not establish complete holder discovery, mutable or
preinitialized deferred bindings, eventual graph reclamation, full real-path
acceptance or backend instruction parity. No full suite, census, coverage or
performance measurement was run. All production changes execute during loading
or publication; ordinary dispatch acquires no instructions, padding, owner
handoff, wrapper or capture protocol.

Conclusion: the public component path now preserves the same Native provider
identity as the existing image publisher, including through pin reopen. Focused
unit and KVM controls pass. L9 remains in progress before L5.
