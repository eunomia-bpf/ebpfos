# Private callbacks published through initializer tables

Question: can a readonly operations table hold an initializer with no patchable
entry, and can its private callbacks survive retirement of the table publication
and loader handles?

Setup: the matched Linux 7.1.8 guest and Source inputs are recorded in
`config.json`. The existing fixture uses real Linux delayed work, timer setup,
completion and callback execution. Its initializer and callback methods have no
Native patchable entry. Source IR comes from the fixture with replacement method
bodies, compiled through the existing shared component pipeline. The Native
property ELF supplies discovery information; the actual kernel module executes
the Native control. The final kernel disables the experimental automatic text
mapping backend. No Native entry page is copied per view.

Readonly operations tables are publication holders. Following an initializer
address through its constant table into every table reader incorrectly made
readers private code holders too. The existing component reader now stops that
address walk at a discovered readonly table. Direct function operands and mutable
storage keep their existing transitive holder rules. The selected Source update
republishes the initializer table and its private methods, work callback, timer
callback and initialization helpers. Its image has no text publication target.

Operations-map preparation previously rejected any loaded graph containing
private function addresses. Removing that rejection alone would free code while
objects still hold those addresses. The map now obtains a cold code lease from
the existing entry journal before publication becomes ready. Map retirement
hands the independent program references to the same journal and existing
stack/escape retirement logic. Original table storage and its Native module
lease can release separately. Failed preparation retains no executable table.
No new code cache, owner capture, wrapper, ordinary call-path check, entry
reservation or NOP padding is added to the product implementation.

| Control | Result |
|---|---|
| Earlier kernel with the same compiled Source image | Operations preparation rejects escaped code |
| Readonly table reader ownership | Pass; table owns private callbacks |
| Mutable storage and direct-function holders | Existing behavior retained |
| Unpatchable initializer-table publication | Pass; trusted eBPF |
| Objects retain private method addresses after loader/link owners close | Pass |
| Actual delayed work and timer callbacks queued before detach | Run private replacement code after detach |
| Original Native objects during publication | Keep original callbacks |
| New objects after rollback | Use original callbacks and addresses |
| Ordinary scalar table update, detach and module removal | Pass |
| Focused component and image/loader units | Pass |

The final execution evidence is `results/autobind-l9/initializer-holder-final-kvm/`.
The guest records the ordinary verifier rejection and successful trusted-tier
loading through the upstream JIT. This is not a verified initializer admission.
The readonly table publishes through the existing optional operations-current
boundary in the diagnostic Native fixture. That extra fixture boundary isolates
code lifetime; it is not an owner-free default binding solution or a claim of
unchanged instructions in that diagnostic fixture. The product changes execute
only during discovery, preparation and retirement. Existing initializer stores
and Linux callback paths carry the private addresses without additional work.

Limits: address-taken graphs remain conservatively retained even after the test
objects drain. This does not prove eventual reclamation or distinguish pointers
stored for later use from synchronous address uses. Table-storage lifetimes still
follow their existing leases; the new code lease does not make escaped table-data
pointers safe by itself. Task-view escaped-graph admission is unchanged. Full
per-container ext4, socket, scheduler and workqueue execution, owner-free holder
dispatch and preinitialized deferred-origin inheritance remain unfinished.

Intermediate setup failures are preserved: the first Source probe also followed
a diagnostic direct reference to the initializer, and the first test assertions
assumed function-component metadata on a table component. The diagnostic now
reads the actual table field, and the final reader uses committed dependencies
plus this holder rule, leaving unrelated shared edits out of its unit evidence.
The final Source compilation succeeds. No full `make test`, census or coverage
measurement was run.

Conclusion: readonly initializer tables can publish private callback graphs, and
operations objects can release their publication storage without freeing code
still reachable from original callback fields. This closes a holder-lifetime
barrier while leaving general L9 dispatch and safe eventual reclamation open.
