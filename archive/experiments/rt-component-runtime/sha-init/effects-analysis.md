# Export ledger and actual binding inverses in one closed epoch

The selected SHA initializers perform no source timer, work, callback or
operations-table registrations. Step 4 therefore covers their two runtime
export records and the actual BPF code registration, rather than claiming
automatic discovery of source registrations that this component never makes.

Separate native/eBPF KVM passes eight export publications, eight partial
metadata rollbacks, eight real kernel publication refusals after metadata
application, eight refused inverses and repaired retries, and seven delayed
inverses from earlier publications of the same code. All 528 requests,
1,056 source initializations, 1,048,576 benchmark initializations and complete
state histories still match. [Results](effects-results.csv),
[ledger transitions](effects-ledger.csv), [all attempts](effects-attempts.csv).

`extension.c` combines the existing effect ledger with the direct BPF link.
Both export records belong to the registering version and its publication
epoch. Failure at the second record reverses the first; an actual EBADF from
kernel link creation reverses both metadata records. Successful removal
clears only this registration's records and closes its real link. A changed
current effect refuses its inverse, retaining closed admission, the code
reference and recovery state. Repair/retry removes the registration without
undoing completed source work or resurrecting a predecessor's ledger.

Code review also found that the step-3 inverse checked a code handle alone.
Reactivating that same resident code reuses the handle, so it could not
distinguish an old inverse from a current one. The inverse now checks the
publication epoch in addition to the retained code reference. The new KVM
test saves the actual earlier epoch, republishes the same code and refuses
all seven delayed inverses. This is a static finding followed by a fixed
negative test; no old-code unsafe execution is claimed.

The first two attempts retain genuine compiled-runtime verifier refusals:
automatic loop outlining creates a helper argument with unknown reference
size. Explicit source unroll directives do not fully unroll the early-exit
loops and do not fix the refusal; those directives are removed. The cold
runtime now uses the ordinary project recipe with bounded-loop callback
outlining omitted. The original bounded loops remain visible to, and are
proved directly by, the stock verifier. Source typing, authority checks,
operations, storage capacity and verification limits do not change. The
component bodies keep their original compiler recipe. Both actual recipes
are retained in the final context record.

Raw `results/rt-sha-effects-20261020-03/` retains two four-vCPU KVM boots on
the same aa8331 L1 image, actual compiler binaries identified by their
hashes, sources, commands, verifier logs and full histories. The previous
code-only path also passes a fresh separate-native pair under
`results/rt-sha-effects-regression-20261020-01/`. These finite tests cover
the supplied complete entry/export inventory. General source registration
generation, timer/work producer closure and OS-wide inventories remain open.

The later [layout/detach analysis](layout-analysis.md) narrows the inverse
claim above: these original runs sampled source calls after the runtime
invocation returned. A deterministic two-CPU test then observed 32 wrong
versions while the inverse had reopened admission but deferred final file
release had not detached the link. The current runtime explicitly detaches
before descriptor close and admission release; the fresh focused test and
both API regressions run on the corrected L1 image. Historical timings and
code readbacks above remain measurements of their original image.
