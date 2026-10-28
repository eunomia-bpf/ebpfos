# In-process shared memory

`Guarantees.lean` binds a plugin closure to a tenant. Its captured private pointer
is part of the binding; the same code may serve both tenants. Either code
version can run in either tenant. `tenantScope` proves that commands only access
that tenant's private cell or declared shared memory. It is not an access test
in the running plugin. `localCertificates` proves own/peer preservation of the
shared flag representation and observation-preserving command independence.
`tenant_guarantees` applies the general composition theorem to any admitted
history. `cross_tenant_read_rejected` rules out the other private cell.

`Model.lean` retains the earlier explicit overlapping trace, address relocation
and unsafe-switch counterexamples. They remain checked.

The native implementation is in `../Examples/plugin.c` and `plugin_host.c`.
The plugin performs a direct atomic private load and shared store. The host
holds the tenant pointer and function pointer, starts concurrent batches,
changes bindings only after joining the old batch, and retains both loaded
objects until after rollback. Joining is cold boundary coordination, not an
added guard in plugin calls. The three phases co-run old/new, new/new, then
old/new while keeping current shared data.

Build/run with `make -C ../Examples run` (or from that directory `make run`).
The host compares aggregate observations after batches finish. This executes
native C and POSIX threads; it is not verified eBPF and has no checked C/compiler
bridge. The Lean result proves the stated abstract protocol; the KVM run tests
the concrete illustration. General C memory safety and compiler correctness
are explicit trust assumptions. No weak-memory theorem is claimed; the example
only loads fixed private values and stores an identical shared atomic value.
