# Stateful typed component call

The real 4-vCPU KVM run loads and seals a separately verified/JITed caller and
provider. The provider owns one frozen, exclusive typed array state map. Each
caller invocation dispatches 100 sequential admitted edges, carrying the typed
return into the next edge. Three invocations produce 300 provider entries and
leave state `307`; an authenticated call to an absent role returns `ENOENT`
without changing that state.

This demonstrates the bounded state resource and constant-stack continuation
shape for 100 dynamic edges, not BusyBox or 100 distinct generated callees.
Execution remains sequential through the existing executor-root edge; no
verifier call-depth limit was increased.
