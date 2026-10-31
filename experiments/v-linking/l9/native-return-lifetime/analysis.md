# Native function-pointer results survive rollback

Question: can a Native version's private callback still be stored after its
returning frame drains, and must that keep the version's code resident?

Setup: the existing generated-operation fixture has a constructor returning a
typed function pointer. Its ordinary caller stores that result in an object.
A separate Native provider supplies a changed constructor and private callback.
The existing Native program and entry-link APIs publish the constructor and a
separate scalar control. No new loader or invocation pipeline is introduced.
These explicitly staged Native fixtures test Native-descriptor lifetime; they
do not establish a backend refusal or authorize Native execution for otherwise
emittable production functions. Program-tier selection is unchanged.

The old kernel's instruction scan sees no `PSEUDO_FUNC` in a Native descriptor,
which has no BPF instructions. KVM reproduces the consequence: after rollback,
the descriptor retires and the provider can unload while the object's private
callback pointer is still stored. The diagnostic never invokes freed code.

The shared lifetime helper now also uses the Native function's existing BTF
return type. A module-owned Native version that can return a function pointer
keeps the existing code lease, just as an address-taking BPF graph does. The
existing BTF resolver handles typedefs and qualifiers. This check runs during
retirement; no call-path instruction, wrapper, producer store, padding or
reserved entry is added. No new metadata or publication gate is introduced.

The corrected KVM control invokes the retained callback after rollback, checks
that a fresh object uses the restored Native constructor, and confirms that
the independent scalar descriptor still retires. The provider remains busy
while its callback may be live. The original target module releases separately.

The before guest is matched Linux 7.1.8 #61. The patched guest is Linux 7.1.8
#62, rebuilt from the retained prepared tree with the actual lifetime-header
change. Both use Ubuntu Clang/LLD 18.1.3 and 2 GiB KVM memory. This is not a
clean-current-HEAD kernel build; unrelated later verifier changes in the kernel
branch were not rebuilt into the prepared image. Modules use the retained
canonical v1.31 encoder. All builds use LINK's existing single build directory.

| Focused control | Result | Raw evidence |
|---|---|---|
| Actual lifetime helper and upstream BTF resolver host unit | Pass for typed code results, scalar/data/void results, Core Native and existing BPF private graphs | `results/autobind-l9/native-return-lifetime/unit.log` |
| Old kernel, stored Native callback after rollback | Descriptor retires and provider unloads; stored pointer remains | `before-opaque-kvm/native_returns/checks.csv.gz` |
| Patched kernel, returned callback after rollback | Callback still returns 337; provider remains resident | `final-kvm/native_returns/checks.csv.gz` |
| Fresh object after detach | Restored Native constructor returns 37 | Same final guest |
| Independent scalar descriptor and original target module | Retire/release normally | Same final guest |
| Independent real ext4/socket/scheduler/workqueue views on rebuilt kernel | Pass with rollback | `real-path-regression/source_work_scopes/` |

The first fixture build accidentally wrote through an inherited peer-source
symlink, producing a recursive include in the build directory. Restoring the
fixture copy and keeping the peer symlink fixes that setup; repository source
was not overwritten. The initial execution input exposed a separate Native
compiler assumption: its caller ignored the constructor's result and used the
known original callback address. That run stops before the lifetime control.
The final fixture uses an empty register-constrained assembly expression to
make the return opaque without emitting a barrier instruction. These failed
inputs and logs remain separate from the successful lifetime control.

Limits: retention is conservative. It does not automatically release when the
object closes, nor distinguish a returned callback in another permanent image.
Native code escaping through out parameters, returned records/data pointers,
globals or integer encodings is not covered by this return-type rule. This is
not a complete escape or retirement proof. Native caller optimization and
reused-work enqueue-origin inheritance remain separate open problems. No
coverage, performance, whole-kernel instruction-parity or full-suite result is
claimed. Complete L9 remains open, followed by L5.

Conclusion: a drained Native frame no longer permits reclaiming a module-owned
version whose typed result may expose code. Actual KVM shows the stored callback
surviving rollback while the scalar control continues to retire.
