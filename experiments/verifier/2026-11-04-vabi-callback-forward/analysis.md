# Forwarding-only callback data protocols

## Question and generic repair

Can an original pointer-bearing source record retain its nominal callback
data ABI when forwarding it is the caller's only object use?

The existing callback-owner descriptor required an independent bounded load
or store even after proving an exact own-body callback data formal. Such an
input retained the inferred byte/untrusted view and could not satisfy the
callback's typed argument check. The shared descriptor now emits the existing
checked **arg:trusted + arg:nullable** contract for that forwarding-only case.

Every selected PHI/select target must still have its original NULL guard and
exact source formal/field prototype. Every corresponding data formal must be
the identical complete source record, with existing qualifier, address-space,
arity and calling-convention checks. Scalar-only records retain their buffer
ABI. Explicit roles and LLVM non-NULL/dereferenceable promises are preserved.
A literal NULL remains a valid entry value; each actual callback call still
checks its own argument requirements. No incoming non-NULL fact, loaded-field
value, target set, Native effect, writer permission or lifetime is invented.

The rule applies to every matching function and binding automatically. It
changes metadata only. It follows no callback target through a callee chain,
adds no ordinary-path instruction and changes neither T nor variadic work.
VERIFY's Native effects and VPOINTER's general producer mechanisms are untouched.

## Setup and E9 first

The SDK is a selected immutable archive of main at the config's base_main,
with the one candidate descriptor change; the baseline substitutes the prior
descriptor into the same preprocessed translation unit. Actual before/after
link commands and both codegens are retained. The modified upstream LLVM BPF
backend is shared. The checkout continued advancing while this comparison ran.

Both arms use the same retained b063a45c7 verifier image, Native49 inputs and
original provider/prepare/load route. Its recorded shared source overlay is
retained in the preceding namespace experiment. The current kernel pin
7ff91a2b0 adds only a libbpf source repair, with no guest-kernel code change;
the focused caller library was rebuilt. Ablation and PLT are disabled. No
fresh whole Native49 image build or six-number M2 measurement is claimed.

The composed E9 recipe ran before C310, using the frozen uniform 250 sample
plus 25 extra targets. There are 271 canonical load attempts per arm and four
unavailable extras, retained as 275 records.

| E9 sample outcome | Before | After |
| --- | ---: | ---: |
| Verified / 250 | 3 | 3 |
| Trusted | 211 | 211 |
| Pipeline failure | 36 | 36 |
| Callx target refusal | 7 | 7 |

All E9 emitted objects are byte-identical. Newly verified and lost functions
are both zero. The three retained verified sample functions are listed in
config.json; the 21 configured extra targets remain trusted.

## Whole C310 replay and successors

All 212 original unsized-callback roots and 98 original callx-target roots
were offered in both arms, including every pipeline failure: **620 attempts**.

| Outcome | Before | After |
| --- | ---: | ---: |
| Exact 'must be referenced or trusted' diagnostic, any argument register | 6 | 4 |
| Same diagnostic on R1 | 4 | 2 |
| Callx target refusal | 72 | 72 |
| Callback-data buffer restriction | 4 | 4 |
| Verified / 310 | 7 | 7 |
| Trusted | 268 | 268 |
| Pipeline failure | 35 | 35 |
| Native | 0 | 0 |

**Newly verified 0; lost verified 0.** This is nominal callback-data progress,
not a complete callback closure or an ownership/effect proof. Both deciding
changes are:

| Function | Before | Next refusal | Tier |
| --- | --- | --- | --- |
| kmsg_poll | R1 must be referenced or trusted | Possibly NULL pointer passed to trusted arg0 | trusted |
| ring_buffer_poll_wait | R1 must be referenced or trusted | Possibly NULL pointer passed to trusted arg0 | trusted |

A source callback may be absent, so forwarding alone does not establish that
its data is non-NULL on every entry. The rule deliberately retains that
residual. Source/incoming context proof is still needed on the call path.

The remaining trust diagnostics are filemap_read_folio and open_related_ns
on R1, and serial8250_set_ldisc and serial8250_set_termios on R2. Native
contracts, acquired-object protocols and general pointer producers remain
their existing obligations.

Six canonical roots change argument tags: kmsg_poll, random_poll,
do_attribute_container_device_trigger_safe, ring_buffer_poll_wait,
event_trigger_set_filter and event_trigger_reset_filter. The latter four
retain their earlier deciding failure (including random_poll's pipeline
failure), so no additional gain is credited. Config.json records their exact
tags and next diagnostics. All **310 executable-section sets are identical**;
304 whole objects remain identical both before and after preparation.

## Focused host and real KVM checks

The existing host harness passes **76 controls**, checking exact callback
record identity, erased/different/scalar-only formals, guarded targets,
nullable forwarding, explicit read-only roles, LLVM non-NULL promises,
instruction preservation and descriptor idempotence. No host test item was
added. The first run accidentally used the archived old harness and failed
its old no-access expectation; the updated harness was copied into the SDK,
rebuilt and passed. Its raw setup failure is retained.

The existing callback-owner KVM check passes **30 load controls** in 42.82
seconds: 16 Native-entry regressions, four ordinary owner callers and ten
paired forwarding-only data callers. The new source fixture removes its
independent task field read and retains its original task and callback NULL
guards.

| Forwarding-only data caller | Before load | After load |
| --- | ---: | ---: |
| Typed current-task producer, NULL callback | refuse | pass |
| Typed current-task producer, matching Native callback | refuse | pass |
| Scalar address 1 | refuse | refuse |
| Incompatible callback prototype | refuse | refuse |
| Literal NULL task, matching callback, original early return | refuse | pass |

These three new focused admissions are not canonical-function gains.
The data callers are load-only; no Native callback executes or attaches.
The unchanged accepted NULL-owner fixture executes 256 inputs with the
expected 0/17 results. Component publication and callback lifetime/effect
closure are not established by these controls.

## Cleanup and conclusion

Initial inspection found no own running job, scratch or superseded unreferenced
output eligible for deletion. After all jobs completed, own scratch was removed
and byte-identical completed owned products were hardlinked while retaining
every named input path. **374,501,376 allocated bytes reclaimed**:
342,269,952 through 944 preserved duplicate paths and 32,231,424 from scratch.
No peer scratch or named historical input was removed. The input-volume usage
receipt records 11,417,399,296 allocated bytes under vabi-inputs, below 15 GB.

The forwarding-only nominal protocol composes on main and exposes two NULL
successors without weakening their checks. Continue C within the direct scope;
72 callx-target refusals and four trust refusals remain. T and V stay stopped.
