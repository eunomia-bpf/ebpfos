# Default bindings keep their resolved Native callable

Question: do default component bindings still work when Source function names
differ from their Native names, including after pin reopen and when choosing a
different compatible Native module?

Setup: Linux 7.1.8, the retained LINK kernel and Clang/LLVM 18.1.3. The existing
scalar syscall and module-method fixtures are compiled through the shared
component driver and packager. Preprocessor renaming changes their Source names;
the Native modules and their ordinary callers stay unchanged. The syscall input
uses the existing complete Native register-frame type and x86 lowering recipe.
Compiler-produced callable tags retain the actual Native names. No explicit
target overrides are supplied to the component API. These are diagnostic Source
bodies, not original Linux syscall implementations. The config records inputs,
recipes and raw evidence.

The earlier loader resolves a callable from its compiler tags, then discards
that resolved name for ordinary text entries. The renamed module program loads
without its required Native context and fails with `Tracing programs must
provide btf_id`. Correcting just that load step produces verified programs, but
the earlier publisher searches for the Source name again and fails with `ENOENT`.
The failed preparations execute no selected workload.

The existing callable preparation now keeps the resolved Native name for text
entries as well as table-only methods. For default cgroup bindings, publication
uses the loaded program's actual Native provider and FUNC ID. Pins retain that
same information. For a global binding, the actual FUNC supplies its Native name,
which is resolved in the provider the caller requests. This permits reusing the
same loaded version with another compatible module. Explicit target arrays still
select every requested binding through the existing path. Kernel ABI, export,
context, ownership and lifetime checks remain unchanged.

| Focused control | Result | Raw evidence |
|---|---|---|
| Earlier renamed-module loading | Missing Native context reproduced | `results/autobind-l9/default-callables-before-kvm` |
| Corrected load step with earlier publisher | Verified loading succeeds; binding fails with `ENOENT` | `results/autobind-l9/default-callables-load-only-kvm` |
| Native IDs, distinct module scopes, explicit targets and failed cleanup | Pass | `results/autobind-l9/default-callables-intake/final-unit.log` |
| Renamed mixed Core/module component | Verified loading, selected syscall, Native peer and rollback pass | `results/autobind-l9/default-callables-provider-kvm` |
| Pin reopen and userspace-owner release | Rebinding and rule-owned module lifetime pass | Same guest |
| Global default through an existing ftrace entry | Renamed callable executes; detach restores Native behavior | Same guest |
| Reuse against another compatible module | Requested provider changes; the other provider stays Native | Same guest |
| Module storage, Core profiler tables and unchanged Linux Source work constructor | Existing regressions pass | `results/autobind-l9/default-callables-regression-kvm` |

The global control holds the original Native objects across selection and detach.
It uses the same loaded program against each compatible module, then repeats after
pin reopen. No owner adopts an object or changes its dispatch protocol. Stock
ftrace supplies the existing global switch point; no entry padding or reserved
instruction is added. All production changes run during loading or publication.

Limits: the mixed component's module methods are prepared and retained beside
its syscall root; they do not execute through per-process private Native text.
The separate global control does execute the compiled method through the original
Native caller. The Linux workqueue regression remains trusted eBPF after its
recorded verifier rejection. This does not establish every holder, mutable or
preinitialized deferred bindings, complete graph reclamation, full ext4/socket/
scheduler/workqueue acceptance, or backend instruction parity. Explicit target
lists still come from the supplied component catalog; this change adds no saved
binding list to pins. No full suite, census, coverage or performance run was made.

Conclusion: default publication now preserves the callable identity already
resolved at load time. Renamed Source bodies, reopened pins, explicit targets and
compatible provider choice pass focused unit and KVM controls. L9 remains in
progress before L5.
