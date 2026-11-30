# Manual composition and lifecycle reports

This is the binding-state mode of `obligations.py`, not another loader. It
reads a version package and the image's current binding-state description
before publication or unlink. No product pipeline invokes it. It publishes,
unlinks, compiles and refuses nothing. An open report exits zero.

```
python3 -m verifier.tools.componentizer.effects.obligations \
  --package /path/to/version-description.json \
  --state /path/to/current-binding-state.json \
  --out results/loader-obligations/version-name
```

The original `--config` mode remains available. To compare committed/source
IR pairs in the package description, additionally pass the already available
`--reader /path/to/source-effects --checker /path/to/contract`. Neither
binary is built by this command. Without them the shared-effects row stays
open; other obligations are evaluated independently.

The command writes a fresh `run-N/report.json`, `obligations.csv`, the consumed
metadata, and source-comparison diagnostics when requested. Every row has its
status, reason, named `PaperClaims.claim_*` premises, external contracts and
mechanism source associations. These associations are not implementation
proofs. In particular old-state acceptance is not claim 4's `retained`
premise, which concerns runnable providers. `claim_4.current` is associated
with the before/after binding correspondence, not proved for a future trace.

## Package input

### Retained evidence

For a historical report, a package description can reference
`{"captured_package":"path/to/original/report/package.json"}`. This reuses
the producer entry map already consumed by the original report, preserving
its original file locations. The paired state contains
`{"retained_review":{"config":"path/to/evidence.json"}}`. The reviewed
configuration selects committed CSV rows by exact field values and labels
each selection `same_package` or `related`, with a correspondence explanation,
scope policy, recorded kernel/source basis and exact missing records for
each obligation. Related cohorts remain separate evidence.

`--config` also accepts `binding_reports`, an array of `name`, `package` and
`state` paths, to run the existing two-input report in parallel. This mode
needs neither source-reader binary. A reproducible real-package review is
`experiments/obligations/loader-side/retained-review-20261123/config.json`.
The output includes per-version counts, every obligation and its missing
records, and `parts.csv` for individually supported protocol subpremises.

Historical receipts discharge bounded transaction/entry availability facts
under the recorded protocol and a well-formed original image. Successful
restoration does not establish acceptance of every new shared state by the
old version. CPU synchronization does not inventory logical operations or
callbacks. A normal accepted code verdict satisfies the code-verdict
condition for any requested policy; a rejected verdict refutes that condition
only with a recorded verified-only scope. Otherwise the full policy row
stays open while its code-verdict part records `refuted`. Refutation is a
report status and exits zero. Current-state freshness is explicitly outside
this historical assessment. The original current-state mode is unchanged.

A producer package directory or its `files.json` can be passed directly.
The reader consumes the existing `image.tsv` entry plan, including per-source
`image.tsv-FILENAME` maps used by the component-version producer. It does not
infer dependencies, layout or effects from object filenames or load tiers.
Additional unit/type/source facts belong in a JSON description referencing
the original producer outputs, without copying or recompiling them:

```json
{
  "id": "ext4/candidate",
  "scope": "left",
  "snapshot": 12,
  "files": "/producer/candidate/files.json",
  "units": [{"function": "entry", "requires": [
    {"kind": "entry", "name": "helper", "provider": "base"},
    {"kind": "type", "name": "state:v1", "provider": "base"}
  ]}],
  "dependencies_complete": true,
  "entries": [{"program": "entry", "entry": "entry"}],
  "compared_versions": ["old"],
  "members": [{"function": "entry",
    "old": [{"version": "old", "ir": "/producer/old.bc", "function": "entry"}],
    "new": {"ir": "/producer/new.bc", "function": "entry"}
  }],
  "writes_complete": true,
  "writes": [],
  "shared_types_complete": true,
  "shared_types": [],
  "verdict": {
    "csv": "/results/candidate-verdict.csv",
    "where": {"version": "ext4/candidate"},
    "field": "published_verified",
    "entry_field": "function"
  }
}
```

`files` can be a map or a map path. `units` and `entries` can be arrays or
existing JSON/JSON.gz paths; paths are relative to the description. `requires`
lists external callee entries and exact type-version names, not private
direct calls inside a unit. An empty requirement list is explicit. Every
unit must appear in the source comparisons; every comparison identifies all
replaced/co-running predecessors listed in `state.co_running`. No new IR is
required merely to obtain a report: absent inputs produce open rows.

For a wholly new component, set `new_component: true`. The candidate still
supplies each member's `new` source. Its replaced-source list can be empty.
The image state supplies `component_contracts`, with a complete-inventory
flag and declarations such as:

```json
{"id":"entry-contract", "scope":"left", "function":"entry",
 "source":{"ir":"image-contract.bc", "function":"entry"},
 "owned_addresses":[]}
```

The source is the image's declared effect reference, not an invented old
component. Its IR path is relative to the state file; a committed `git` source
uses the existing source-reference format. The same differential comparison
checks that reference and every actual co-running predecessor independently.
References are named `image-contract:ID` in the evidence. Private-address
authority comes from the image declarations, intersected when several apply.
The proposed member's `owned_addresses` cannot expand it. Missing image
declarations remain open even when there are zero predecessors.

For a new component's shared field writes, image invariant contracts use
`version: "image"` and the target `scope` in `state.contracts`, alongside the
same versioned type, field and finite invariant fields documented below.
Every shared value must satisfy these image contracts and all supplied peer
contracts. Changed versions continue to compare every old version as before.

`writes` is a complete source-derived field/value summary, with private
writes `{"shared":false,"owner":"left"}` or shared writes
`{"shared":true,"type":"state:v1","field":"count","values":[1,2]}`.
Ownership, alias freedom and exhaustiveness are supplied contracts, never
inferred from the proposed write set. Field names alone grant no authority.
Shared types contain `name` and a full structural `layout` with `size`,
`alignment` and `fields` (each field's type, position, width and other layout
attributes). Compare the actual representations, not per-object BTF IDs.

## Current binding-state input

This input describes observations from the existing loader/kernel mechanisms.
It is not produced by searching source for protocol names. Keep the original
state observations with the run. Only mark an inventory complete when the
observed mechanism actually enumerates it; unknown deferred work or suspended
frames remain unknown. A passing historical workload is not such an inventory.

| State field | Meaning |
|---|---|
| `snapshot`, `commit_snapshot`, `coherent` | Actual binding snapshot at link preparation and at commit observation, and whether the mechanism state was captured coherently. The package's link snapshot must match both. |
| `complete` | Map of inventory names to true/false. Missing or false yields open for affected obligations. |
| `providers` | Rows with `id`, `resident`, `runnable`, `scopes`, supplied `entries`, exact versioned `types`, `depends_on` provider IDs. Include staged versions already loaded before publication. |
| `bindings` | Current `scope`, `entry`, `provider`, and `providers` reference list per row. |
| `entries` | Complete required `scope`, `entry` map, including entries retaining the Native version. |
| `rules` | `id`, `scope`, `entries`, retained `providers`, `require_verified` from the image's scope policy. Candidate metadata cannot relax this policy. |
| `co_running` | Every replaced or co-running predecessor's `id`. |
| `component_contracts` | For wholly new components, declared image effect references with `id`, `scope`, `function`, `source`, optional `owned_addresses`. Mark this inventory complete explicitly. |
| `authority` | Image field authority rows with `scope`, exact versioned `type`, `field`. |
| `contracts` | Image contract rows with `version`, `type`, `field`, `invariant`. Supported invariant: `{"kind":"field_values","values":[0,1,2]}`. |
| `shared_types` | All current shared representations with the same shape as package `shared_types`. |
| `selection` | `mechanism: "kernel_rule/rule_tasks"`, `outermost: true` only when the actual binding route resolves at that boundary. |
| `publication` | `mechanism: "text-poke-epoch"`, `quiescent`, `operation_boundary` observations of the prepared publication. Stopped CPUs alone do not imply the latter. |
| `active`, `queued`, `callbacks` | `id`, `decision`, original `captured_decision`, retained `providers`. Include queued continuation/callback inheritance. |
| `decisions` | Decision `id`, `retained`, exact `providers`. The work's providers must match its decision's providers. |
| `threads` | `id`, all `providers` reached by running and suspended old frames, not only currently scheduled CPUs. |
| `journals` | `id`, `version`, `old_version`, `snapshot`, `saved_before_publication`, `pending`, `remaining`, retained `providers`, forward `patch` and saved `inverse`. |
| `operation` | `kind: "publish"` or `"unlink"`, plus ordered `unlink_order` provider IDs. An explicit empty order means no retirement is planned. |

Each journal patch edit is `{"scope":"left","entry":"entry",`
`"before":"base","after":"new"}`. The inverse must reverse every edit's
before/after providers exactly. Forward keys are unique; foreign journal
patches must not overlap. Before providers must still match the current
bindings, and both provider sets must remain runnable. `pending: true` and
`remaining: []` describe the prepared inverse request, not a claim that the
request already executed. Current-state acceptance checks all possible new
shared field values against the old version's supplied contracts. No shared
writes is the supported vacuous case.

Retirement examines thread frames, active operations, queued work, callbacks,
decisions, rules, bindings and inverse journals. Provider order is evaluated
separately: a correct dependent-first order can coexist with outstanding
references, leaving retirement open. Availability evaluates every required
entry both currently and after the supplied publication/unlink plan. This is
not a separate native fallback or an executable call-path check.

### Escaped code addresses

The package also declares `stored_address_sites_complete` and
`stored_address_sites` (an array, JSON path, or the retained
stored-callback-sites.csv). Each site has `id`, `version`, `callback`,
`storing_function`, `object_field`, and all containing `providers`. For a CSV,
`program_bindings` maps every named object to its actual provider ID; missing
copies stay open. The CSV's source survey is partial until its missing IR,
aliases and indirect stores have evidence; listing known sites is not a
complete-inventory assertion.

`state.held_program_refs` records `version`, `provider`, `kind:"program_fd"`,
`program_id`, `fdinfo_program_id`, `holder_pid`, `fd`, `holder_alive:true`,
`fd_open:true`, `acquired_before_retirement:true`. These are observed holder
and `/proc/PID/fdinfo/FD` facts, not a planned PID or program-name match.
The referenced state provider has the same program_id and is resident.
The experiment's holder JSON supplies acquisition observations; the workload runner must
refresh its process/FD liveness after rollback rather than treating an old
ready file as proof the holder is still alive.

Each report writes escaped-addresses.csv and includes per-site coverage in
the retirement row. A live matching FD covers that containing graph, while
unknown census leaves the full obligation open. Requesting physical retirement
of a provider still named by a reachable site also stays open even when its
reference is held: holding the program postpones reclamation. This manual
report neither releases a version nor changes the loader or kernel.

## Evidence boundary and supported sufficient cases

All conclusions are conditional on faithful, complete package metadata,
coherent mechanism observations, source extraction, ownership and contracts.
Equal snapshot numbers in files do not lock kernel state: a subsequent change
invalidates the report. Source-effect identity/commutation/ownership uses the
existing differential effects implementation, with its existing limits.

Finite independent field-value contracts can discharge the corresponding
invariant and old-state acceptance rows. Correlated/relational invariants,
unsupported aliases and unbounded value summaries remain open. Equal full
layouts discharge representation compatibility. A changed layout stays open
until migration and inverse correctness have evidence; merely naming two
functions does not prove it. This implementation supplies no migration
execution proof. A verified-policy row requires successful executed stock
verifier records for every packaged entry, including explicit `verify_rc=0`;
trusted/proof-skipped records cannot discharge it.

## Small-package controls

Commit the code before running the focused controls:

```
python3 verifier/tools/componentizer/effects/test_loader.py \
  --reader .build/verifier/source-effects --checker .build/verifier/contract/contract \
  --out results/loader-obligations/controls-01
```

This uses small in-memory packages and the real CLI/producer-map format. It
creates no object, image or guest. The optional reader/checker arguments also
exercise the actual differential-source path on committed read-only LLVM IR.
It retains case results and CLI output.
`test_small_packages` is also one standalone pytest item. These are host
diagnostics, not Linux execution evidence.

## Workload integration

Run the same command manually on phobos-vt for the whole ext4 and virtio-net
upstream candidate packages under
`/workspaces/store/trees/edit-loop-native/raw/final-real-components/`, M10's
`alloc_pid`, `filemap_get_entry`, `inet_hash_connect`, `loop_add` packages, and
the five case-study-2 candidate packages from jobs 1905–1909, and the fixed
`map_create` component of paper todo item 15. Its planned per-arm packages are
`.../raw/case4-map-create-20261122/{native,aot}`; use the actual producer output
paths from the completed preparation. Use their actual
producer maps and the current image's observations, not the historical
synthetic package used by these controls or a baseline census verdict.

The exact whole-application producer package paths in the existing plan are
`.../final-real-components/ext4/candidate` and
`.../final-real-components/virtio-net/candidate`. Keep each invocation's scope,
image/kernel, raw observations and output directory with its results. If an
inventory cannot be obtained through the existing mechanisms, omit it or
mark it incomplete and publish the open reason; do not invent completeness
or modify the pipeline to obtain a discharge. No image recompilation is
needed. Commit per-version JSON/CSV results through Git for VERIFY's final
safety table; do not edit the paper. The requested real-version counts stay
unmeasured until these actual package/state reports arrive.
