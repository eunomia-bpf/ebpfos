# Operations storage retains its defining provider

Question: can a table found through a module's split BTF use its actual Core
storage, while a module-owned table with a shared Core record type keeps its
module ownership?

Setup: `config.json` records the matched Linux guest, Native fixture, compiler,
prepared inputs and commands. The existing generated-operations controller
loads scalar Source syscall programs with their actual Native register-frame
prototype and checks their verified tier. It prepares a Core syscall table
using the variable inherited through the fixture module's split BTF. The same
control prepares a module-owned file-operations table whose record type is
inherited from Core. Existing operations-map APIs, BTF field resolution, rule
publication and per-view data mappings are reused. There is no second loader
or provider registry.

Preparation previously treated every nonzero BTF descriptor as the owner of
storage. A module's BTF includes inherited Core variables, but their storage
is not in that module. Programs could load successfully before operations
preparation failed to find a valid Core table.

The existing kernel allocator now follows the variable's BTF ID into its
defining provider, retains that BTF, and acquires the module lease only from
that provider. A shared record type never changes a variable's storage owner.
Core variables also accept an explicit vmlinux BTF descriptor, through the
same rule as the existing implicit Core scope. Existing shape, size, Native
storage and program checks remain in force. All changed work is cold map
preparation; table and syscall dispatch instructions are unchanged. No private
Native text, padding, entry reservation, owner handoff, wrapper or capture is
added.

| Control | Result |
|---|---|
| Previous kernel | Verified programs load; inherited Core storage fails to prepare |
| Module-owned variable with a Core record type | Keeps module provider identity |
| Core variable inherited through module BTF | Prepares against Core storage and reports Core provider identity |
| Explicit vmlinux BTF descriptor | Uses the same Core storage owner |
| Inherited-table rule and module initializer-table rule | Compose in the selected group |
| Independent group | Keeps Native callbacks and syscalls |
| Function/data aliases and Native control slot | Existing ownership checks pass |
| Private work/timer callbacks after loader and rule closure | Pass; trusted Source initializer |
| Data, syscall and new-object rollback | Pass |
| Matched fixture removal after retirement | Pass |
| Actual provider-selection code with reference mocks | Core, module, nested base, unavailable owner and failed FD controls pass |
| Existing BTF field and syscall preparation units | Pass |

Raw baseline evidence is `results/autobind-l9/inherited-provider-before-kvm/`.
Final real KVM evidence is `results/autobind-l9/inherited-provider-final-kvm/`.
The scalar syscall diagnostic is verified eBPF. The unchanged private
initializer records ordinary verifier rejection and trusted-tier loading
through the upstream JIT. The tests use actual Linux workqueue and timer
callbacks; the diagnostic syscall functions are not Linux-source syscall
implementations. Host reference mocks establish cold selection and reference
handling only. Their initial missing standard include and formatting warning
are retained in the failed harness log; the corrected harness passes.

Limits: this closes operations-map provider selection through inherited BTF.
It does not change the separately scoped function-entry interface, infer
indirect targets, rebind arbitrary mutable fields, or solve the originating
choice of preinitialized work. Existing conservative callback-graph retention
and paging restrictions remain. Module provider identity is checked in KVM;
the focused reference unit checks lease acquisition without claiming a complete
module-lifetime proof. Full L9 Source ext4/socket/scheduler/workqueue acceptance
and L5 remain open. No full `make test`, census, coverage or performance run was
performed.

Conclusion: operations maps select their Native storage and lease from the
variable's defining BTF provider. Split-BTF inheritance no longer prevents
valid Core field bindings, and shared types no longer imply shared storage
ownership. L9 remains in progress.
