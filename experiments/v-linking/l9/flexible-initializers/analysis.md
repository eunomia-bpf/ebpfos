# Recover callback holders in initialized flexible arrays

Question: can automatic holder discovery recover declared callbacks from a
concretely initialized flexible array without assigning neighboring fields to
an embedded flexible member?

Setup: extend the existing Source type walker and operations-table analysis.
Clang's debug array description omits the bound of a flexible member, although
the LLVM global has a complete initializer and allocated extent. The previous
reader drops its operations holder. The corrected reader uses the existing
allocation extent when resolving initialized cells, keeping declared bounds
for fixed arrays. The shared type walk records whether an incomplete dimension
can occupy the allocation tail. Array elements and non-tail embedded members
cannot borrow the rest of their containing allocation. This is discovery;
it supplies no memory permission or compiler, verifier or JIT verdict.

The focused host controls compile and execute ordinary Native callbacks, then
compare fixed and flexible declarations through the shared component reader.
An embedded flexible member followed by a separate callback exposes a false
binding in the initial extent-only attempt. The final tail-aware walk keeps
that callback under its actual field path.

The KVM setup uses the retained LINK Linux 7.1.8 kernel, the existing operations
module fixture and the shared Source compilation and image publication path.
Native BTF describes a bounded array; Source uses a flexible declaration with
the same initialized physical storage. Both builds replay the same configured
C unit. The actual linked module ELF supplies table coordinates. The existing
extractor, lowering, storage binder, upstream LLVM BPF backend, packager and
image loader publish the recovered callback through the cgroup kernel mapping.
The module has no patchable callback entry or object-owner adoption API.
The passing inputs retain the committed compiler entry convention compatible
with that kernel, as in the preceding integer-initializer PoC; unfinished
compiler/kernel entry work is excluded. Its load-only root is not published
on the Native call path.

| Focused control | Result | Raw evidence |
|---|---|---|
| Previous reader, fixed array | Pass | `results/autobind-l9/flexible-initializers/before-unit.log` |
| Previous reader, flexible array | Missing holder | Same log |
| Initial extent-only walk, embedded flexible member | Wrong neighboring-field binding | `results/autobind-l9/flexible-initializers/intermediate-unit.log` |
| Final fixed/flexible and embedded-member controls; existing discovery tests | Pass | `results/autobind-l9/flexible-initializers/final-unit.log` |
| Source replay using actual Native module coordinates | Emitted | `results/autobind-l9/flexible-initializers/final-preparation.log` |
| Cgroup mapping, selected callback and unchanged other method | Verified eBPF; pass | `results/autobind-l9/flexible-initializers/image-kvm/image/run/` |
| Detach and original table address | Restored; pass | Same guest |
| Missing field and conflicting program targets | Publication fails; no workload; Native behavior retained | Same guest |

The conflict input loads separate instances of the same emitted object and
binds them to the same valid field; the existing publisher reports ENOTUNIQ.
The invalid input names an absent field and reports ENOENT. Both retain the
original Native behavior after failure. No new rejection rule is introduced.

Setup failures are retained: the first module build lacked the shared pair
initializer macro in the new fixture branch; the corrected build succeeds.
A following preparation caught stale module coordinates, before any guest
publication. A missing host Python command initially left negative inputs
unprepared; the test stopped on the missing inputs before KVM. The configured
venv prepared them and the final real guest passed.

Limits: Native BTF in the guest has a bounded array. This does not establish
publication through a zero-length Native BTF array, general dynamic array
capacity, mutable callback stores, deferred-origin inheritance or a whole-image
safety proof. It adds no new original ext4, socket, scheduler or workqueue
execution claim. No coverage, census, performance or full-suite result is
reported. Complete L9 remains unfinished before L5.

Conclusion: one shared discovery rule recovers callback holders from complete
flexible-array initializers while preserving the boundary of embedded members.
The recovered Source callback publishes and rolls back through the existing
per-view mapping, with no inserted call-path instruction, padding or owner
cooperation.
