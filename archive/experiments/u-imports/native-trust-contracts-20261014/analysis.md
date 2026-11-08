# Required typed arguments at native calls

U's largest group in WK's open BusyBox measurement contains **29** functions
rejected with `must be referenced or trusted`. This comparison adds **0 own
bodies and 0 complete loads**. Eleven objects gain fourteen distinct checked
argument contracts, then reject the measurement caller's byte-buffer input.
The other eighteen keep their earlier pointer failures. Every function's write
authority stays byte-identical. WK's next containing run is pending.

The compiler follows an unchanged formal into an unconditional entry-block
call with an actual matching-image native prototype. Its existing typed-pointer
requirement becomes `arg:trusted` on the compiled caller and propagates through
ordinary global forwarders. Every BPF caller must satisfy the existing verifier
check. This is a required interface, **not an all-caller trust inference**.
Conditional calls, pointer selections, arithmetic, reloads and integer addresses
provide no new requirement; explicit source contracts and qualified or optional
native arguments remain unchanged. Scoped reference/RCU/ownership transfers
still encounter the existing global lifetime checks. No kernel checker or
budget changed; no native entry or KOperation was added.

For address-only forwarding, an opaque source pointer can use the complete
record from the checked native prototype. The first execution fixture retained
a FWD in BTF and rejected with `reference type('FWD task_struct') has no matches`.
The final compiler completes this parameter description through the existing
BTF importer, preserving executable operands. Source field accesses cannot use
that opaque case. Thirteen host controls include direct/transitive forwarding,
this completed record, optional calls, explicit untrusted input, conditional
calls, loads, selections, arithmetic and wrong pointees. Twenty existing object
argument controls and the full matching-source native import suite pass.
The existing readonly-record suite fails identically before and after at its
old literal count: expected 19, observed 24; this is not a new rule regression.
Its two first-stage outputs are retained with the controls.

## Scoped measurement

Raw evidence is `results/u-native-trust-contracts-20261014/`:
`selection.json.gz`, `prefixes.json.gz`, `objects.json.gz`, `identity.json.gz`,
`scope-0-*`, `scope-1-*`, `scope-2-*`, `scoped-object-hashes.json.gz` and
`readback.json.gz`. [Every verdict, contract and differential record](data.csv)
is extracted by [report.py](https://github.com/eunomia-bpf/ebpfos/blob/a85dde165e013b205246faf1bc4bf9b3369ffe9d/archive/experiments/u-imports/native-trust-contracts-20261014/report.py). All 58 paired KVM loads finish with
complete terminal receipts. Thirty-six unchanged objects retain the same
paired behavior; the eleven changed objects reject their callers before their
own bodies are checked, so they receive no own-body credit.

Twenty-seven exact pre-type load units were restored from WK's retained P9
records, with real callees intact; `d_instantiate` uses its exact standalone
unit route. All 28 corresponding before objects match WK byte-for-byte.
`____fput` uses its exact compiled unit with a reconstructed driver: its before
object differs from WK and is compared only within this new pair. Both arms
still reject the original callback-to-file pointer. No canonical IR, BTF or
image was copied; only selected derived units were materialized. Final products
match all 58 objects recorded by the scoped KVM receipts, including after the
opaque-record correction; that correction changes only the execution fixture.

Compiler base is `bd50987d7b379309b147975c57983934649b2d8e`; the changed pass
and header are frozen under the raw source archive. Actual L1 image is
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`,
BTF `1e8a7570b1a3bf076219af2a83fd1b9064bc1851d6f5dda3b20380b81ebd2279`.
The group uses WK's loader, four CPUs, 4096 MiB and unchanged verifier budgets.
The complete authority tables are computed before load and agree in all 29
pairs. This is a scoped compiler comparison, not a whole-image batch.

## Execution and remaining work

The final fixture executes compiled `owner_forward` through a stock current-task
producer and the already declared original `task_dump_owner`. Its thirty
processed instructions admit; **2,048/2,048** returned records match a separate
native Linux guest. The native oracle reads `/proc/self/status` ownership, whose
original proc implementation uses `task_dump_owner`, and performs the same
scalar combination. Both guests observe uid/gid 0; this is a bounded comparison
of this live-task case, not a proof of all ownership states. No rejected
production function executes. NULL, scalar 7 and an explicitly untrusted
compiled caller reject the new contract; the before fixture rejects too.

Raw `execution-native-*` and `execution-bpf-*` retain outputs and verifier logs.
The separate native image is canonical `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Fixture guests use four CPUs and 1024 MiB. Initial FWD, missing component context
and attempted updates to an owned input map remain under
`initial-forward-declaration/`, `initial-component-context/` and
`initial-owned-map/`; none established a successful execution. The final fixture
uses the existing component loader with empty write authority and passes scalar
input through the syscall context. It preserves the native permission and map
ownership checks. The initial host compilation with retired architecture headers
is retained; the final address-only fixture requires no such headers.

**Annotations:** production safety annotations added **0**, existing total **1**.
Fourteen generated argument contracts are listed in the CSV. The negative
execution fixture contains one explicit `arg:untrusted` test profile.

All 29 production roots still need admitted caller inputs or field/storage
lifetime proofs; NULL checks alone do not establish reference or trust.
`pcpu_next_md_free_region` still rejects arithmetic on nullable metadata;
its last matching standalone receipt is 63/60 processed. The current real
callee in `pcpu_chunk_refresh_hint` still rejects nullable metadata arithmetic
at 877432 processed. This step does not remeasure or repair those allocator
closures, construction/linked/deleted phases, or the remaining field tables.
