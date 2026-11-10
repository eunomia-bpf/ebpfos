# Component composition: historical discovery diagnostics

The requested live composition experiment remains incomplete. These numbers
characterize the **old isolation inputs before rebuild job 224**, read by
job 221 at repository revision `be21fcdf44ab2b87932b638da661b72f8ac157fb`,
kernel `882409f4309717d8ea96c0d3d4b3daa3a0eadd1c`. They do not characterize
the rebuilt image and do not establish live replacement. The coordinator
stopped discovery after about 81 minutes; the whole queued task lasted
83 minutes. Its completed global report contains 12,402 components and
325 marked eligible (2.62%). Per-view discovery was unfinished.

## Which components and why ineligible

There are 9,308 function holders (zero marked eligible), and 3,094 operations
holders (325 marked eligible). The rule is image-derived private closure
membership, not a handwritten subsystem or target list. Eligibility is the
reader's conjunction of runtime presence, complete observed inline ownership,
bound entries, absence of missing native holders and a nonempty entry set.
It establishes neither compilation nor verifier/load/execution success.

Four disjoint combinations account for all **12,077** ineligible components:

| Recorded reason combination | Components |
|---|---:|
| Unbound entries only | 2,561 |
| Incomplete inline ownership only | 2,109 |
| Both incomplete inline ownership and unbound entries | 5,633 |
| Boot-only and no runtime entry points | 1,774 |

Individual reasons overlap: 8,194 components have unbound entries, 7,742
have incomplete observed inline ownership, and 1,774 have each of the last
two flags. Missing native holders contributes zero in this catalog.

The following classification uses the source file of a function holder, or
the source files of an operations holder's entry methods. The actual syscall
table holder and its retained table-entry membership take precedence. Mixed
source families and unresolved owners remain separate. This is a classification
of **component holders**, not a count of functions reachable in each subsystem.
The syscall row is one large holder with **369 entry points and 8,834 members**;
it is not one syscall. Its only recorded blocking class is incomplete inline
ownership. Counts per individual reason overlap within a row.

| Holder source family | All | Eligible | Ineligible | Unbound entries | Incomplete inline ownership | Boot-only / no runtime entries |
|---|---:|---:|---:|---:|---:|---:|
| File systems | 945 | 14 | 931 | 619 | 663 | 102 |
| Network | 1,343 | 66 | 1,277 | 833 | 932 | 106 |
| Drivers | 1,543 | 27 | 1,516 | 1,066 | 961 | 183 |
| Scheduler | 182 | 1 | 181 | 157 | 125 | 17 |
| System calls | 1 | 0 | 1 | 0 | 1 | 0 |
| Mixed source families | 117 | 3 | 114 | 0 | 114 | 0 |
| Other core sources | 7,993 | 214 | 7,779 | 5,519 | 4,946 | 1,088 |
| Unresolved source | 278 | 0 | 278 | 0 | 0 | 278 |

Unbound entries further classify as `missing_entry` in 8,148 components,
`noinstr` in 39, and discarded text in 7. These rows count components bearing
each kind, rather than counting entry functions. Their generator is
[report.py](report.py); the committed extracts are [counts](results.csv),
[subsystems](results-subsystems.csv), [reason combinations](results-reasons.csv)
and [entry kinds](results-entry-kinds.csv).

## Generic mechanisms and limits

- **Unbound entries:** existing private page-table views and automatic binding
  can supply instruction bindings without a reserved global text slot. Global
  publication still needs automatically generated entries or the existing
  enclosing-holder closure. A new-image per-view discovery and actual live
  run must establish how much of the class this removes. Deferred and blocked
  work consistency remains a separate, unproved obligation.
- **Incomplete inline ownership:** capture and connect the Native compiler's
  DWARF, optimizer input/remarks, substituted-result caller graph and precise
  source scopes. A generic provenance repair can remove shared uncertainty
  across many holders; its actual effect must come from regenerated counts.
- **Boot-only / no runtime entry:** these 1,774 components are classified after
  init-memory retirement. A live binding mechanism does not resurrect the
  retired code. Boot/AOT execution and live replacement require separate rows;
  these flags cannot be counted as a successful runtime replacement.

Thus this historical global ratio falls far short of evidence for arbitrary
filesystem, driver, scheduler and syscall implementation replacement. Generic
mechanisms have identifiable targets, but their promised reach is not a result.

## Resource cost and next image

The old complete global catalog is **1,431,416,805 compressed bytes**; its two
scalar CSVs total **1,048,399 bytes**. The coordinator observed about 41 GB
resident, with an earlier 41.5 GB sample. The killed job retained no exact
maximum-RSS receipt. It held the shared tree for both scope passes; the
per-view result was not completed.

Job 228 generated this breakdown from the retained catalog with upstream
`jq --stream`, retaining only root/source/entry/flag facts. It took
**839.388 seconds**; Python's maximum RSS was **80,844 KiB**, and maximum child
RSS was **13,732 KiB**. These are analysis-process resources, not the old
reader's peak and not the new reader's performance. Raw inputs and outputs:

- `/workspaces/store/trees/edit-loop-native/inputs/components/catalog.json.gz`
- `/workspaces/store/trees/edit-loop-native/raw/component-history-221/`
- `/workspaces/store/trees/edit-loop-native/raw/steps-components-history-20261110/`

The committed queued target `components-history-report` runs:

```
python3 experiments/usecases/component-composition/report.py --catalog /workspaces/store/trees/edit-loop-native/inputs/components/catalog.json.gz --out /workspaces/store/trees/edit-loop-native/raw/component-history-221
```

Rebuild job 224 completed config, Native, tools, Source units, export, AOT and
boot. The replacement report path lazily reads one bitcode function body at a
time, retains compact graph facts and interned source/physical identities,
then releases the body. Both binding scopes share one source intake. It
streams scalar/source-holder CSVs and only the selected complete closure;
it leaves optional address-copy use analysis explicitly unperformed. It does
not add a compiler/verifier/runtime admission rule. Focused equivalence and
resource checks precede the single new-image discovery. Its actual peak,
output size and elapsed time remain pending; syntax success and tiny fixtures
cannot establish the full-image resource bound or the composition claim.
