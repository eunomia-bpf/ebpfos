# Design

## Principle

Object identity and application-visible abstract state persist;
implementations may die. Subsystem hooks are temporary Linux adapters, not the
component model.

## Replacement model

A component contract is

\[
C = (I, O, A, \longrightarrow, Inv, Cap),
\]

where `I` and `O` are typed calls and results, `A` is abstract state,
`\longrightarrow` is the allowed transition relation, `Inv` is the invariant,
and `Cap` is the authority required by the implementation. A concrete
implementation is

\[
M = (X, \delta, \alpha), \qquad \alpha : X \rightarrow A,
\]

where `X` is concrete state, `\delta` executes calls, and `\alpha` maps concrete
state to the contract state.

The running OS is

\[
K = (G, H, Q, \rho, e),
\]

with typed component graph `G`, stable object-handle routing `H`, uniquely
sequenced in-flight calls `Q`, capability ownership `\rho`, and epoch `e`.

Replacing `M` with `M'` using migration `\mu : X \rightarrow X'` is admissible
only if:

1. `\alpha_M(x) = \alpha_{M'}(\mu(x))` at cutover;
2. imports and exports satisfy the same contract or an explicit adapter;
3. `Cap(M')` is a subset of the authority delegated to `M`;
4. every call linearizes wholly in the old or new epoch, never both or neither;
5. the new implementation refines the contract's application-visible traces;
6. the old implementation remains rollback-safe until the new epoch commits.

Typed open transition systems compose by connection, parallel composition, and
feedback. The target theorem is that local replacement preserves global
application traces when component guarantees satisfy neighboring assumptions
and shared-object invariants name every required coordination edge.

The unit each cutover condition is stated at, and how a logical component
relates to the independently loaded BPF programs that implement it, is in
[`component-model.md`](component-model.md): a component is a 1..N program
package, not one program; publication and rollback are atomic epoch switches
over that package.

## Host-dependency objective

For workload distribution `W`, define

\[
D_L(K,W) = E_{\tau \sim W}[\text{calls into retired Linux providers per operation}].
\]

The system evolves a verified graph under semantic and SLO constraints while
driving `D_L` toward zero. Counting hooks or loaded programs is not a proxy for
this quantity.

## Runtime direction

Each live object is addressed by a stable handle containing a contract,
implementation epoch, capability rights, and a reference to versioned state.
Replacement proceeds through load, authority/type check, shadow execution,
state copy plus concurrent-delta capture, invariant check, atomic routing
cutover, old-epoch drain, and commit or rollback. Cross-object invariants add
only the coordination edges they actually require.

Linux initially supplies every implementation and the unmodified application
ABI. Adapters progressively register Linux objects in the stable registry. eBPF
components then take ownership of real operations. Linux C also initially
implements machine control, verification, capabilities, and epoch switching,
but those facilities are self-eliminating migration scaffolding. The terminal
machine substrate is generated or verified non-C code and exposes only the
minimal hardware and component-execution primitives described in
[`zero-c-architecture.md`](zero-c-architecture.md).

## First vertical slice

A stock BusyBox parent keeps an already-open `O_APPEND` tmpfs regular-file
descriptor while three workers retain independent open-file descriptions for
the same inode. A stable SRCU route binding wraps the tmpfs
`read_iter`/`write_iter` entries, initially delegating to split native bodies.
It then transfers canonical bytes and future transitions to a map-backed eBPF
provider, changes to a physically different eBPF state layout, and survives a
provider that mutates its own map before reporting failure.

The nucleus may route calls, enforce immutable rights, assign epochs, move
opaque export/import chunks, and audit commits. It may not execute file append
semantics or encode a provider's concrete layout on the claim-bearing
post-cutover path. Success requires stable PID and parent FD/OFD, stable worker
file cookies, inode and rights; calls completed during copy; a bijection between
nucleus-independent ptrace history and commits; independently reconstructed
final bytes; a fresh rollback epoch; and zero post-cutover entries into the
instrumented tmpfs bodies. The
earlier custom CELL object remains a bounded dependency test for these nucleus
mechanics.

The current single-object TLA+ model covers only the pure-transition CELL
protocol. The file slice requires an explicit correspondence map for opaque
chunk transfer and fault-after-private-mutation recovery before its runtime
trace can be treated as evidence for the same refinement theorem.
