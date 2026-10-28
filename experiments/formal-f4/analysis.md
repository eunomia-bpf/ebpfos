# F4: paper and related work

The current paper revision is merged in
`298f73133219e53b38b83006518caa5e6f91eb1a`. The paper, bibliography and supplied
related-work draft live under `formal/paper/`; the old `docs/paper/formal/`
location was moved in `7de1e9f638` rather than retained as a second paper.
Every theorem in the paper names its checked Lean declaration. No generated
PDF or cache is committed, and nothing has been submitted outside the repository.

The central new result is one evolving running system: growing admitted code
families, typed object lifetimes, dependency leases and staged switches share
the running binding store. Finite and infinite composition preserve operation
configurations, scope projections, current representations, call lifetime and
layout validity. The atomic switch reference permits explicit object-only
lifecycle publication; a process/global factory change still uses commit.
Future code establishes its invariant on current data when admitted. It needs
no initial-state invariant before proposal.

Cold ownership derives saved-code residency across the same mixed history.
A prepared inverse request then has an actual successful return preserving
current data, object descriptors/references, layouts, required runnable entries
and untouched bindings. Newborn entries need no old snapshot binding. Private
abort remains available while object calls run. Scheduler fairness, arbitrary
source termination and eventual quiescence are not inferred from controller
bounds or code retention.

The plugin instance now constructs admission of new code during an active old
object call, preserves its direct read and derives saved-factory residency.
Its arbitrary continuations use the joined theorem. The eBPFOS scalar family
discharges admission obligations from actual LLVM/ELF proof data and supplies
complete instruction runs/source commands, under the stated native extraction,
JIT and cold transition contracts. The distributed instance retains its
resource composition and exact node/version/response histories. Native examples
and kernel observations are not treated as C/compiler or allocator proofs.

The related-work positioning and LaTeX section incorporate RELWORK's eleven
rounds, including the bigger running-system contribution. They credit prior
version consistency, update validation, rely-guarantee, unloading, concurrent
refinement, Cordis realms/recovery, object-based updating, distributed version
consistency and static admission. The search's partial-reading and artifact
limits remain explicit. No new literature search was performed, and no
universal priority claim is made.

`make formal` passes. The full `make test LIT_JOBS=8` passes with 1,566 host
tests, five skips and 60 deselections; all 346 supported lit cases pass, with
201 unsupported. Raw output is `results/formal-evolution-theory/make-test.log`.
Subsequent changes are Lean proofs and documentation; they do not change those
host/compiler paths. The full accepted proof project and native object-host and
distributed-worker examples pass in KVM under
`results/formal-evolution-instances-accepted/`. An earlier guest was started
before a Lean type-annotation error was resolved; its real failure remains in
`results/formal-evolution-instances-final/`. The corrected builds pass.

The final manuscript builds with Tectonic on the host and, together with all
current Lean proofs, inside real KVM. `evolution-config.json` names the retained
source/runtime inputs. `results/formal-evolution-paper/paper/status.txt.gz`
records both successful statuses; formal-build.log.gz and paper-build.log.gz
retain actual output, and the guest PDF remains with that raw output. The
host PDF is `/var/tmp/ebpfos-formal/paper-evolution/main.pdf`. Existing Tectonic
bibliography-rerun and underfull-line warnings remain visible in the logs.

Actual verified scalar kernel execution remains under
`results/formal-f3-scalar-callable/`; production object-table retention through
factory return, duplicated references, handle closure and final module removal
remains under `results/formal-objects-kernel-current/`. Those are distinct
execution cases and retain their stated source/JIT and native-platform limits.
The joined theorem closes the former separation of admission, object lifetime
and staged switches. Physical migration retains its separate simulation model;
a general Linux body/compiler bridge, weak memory and concrete allocation are
still outside the checked fragment, rather than silently claimed as proved.
