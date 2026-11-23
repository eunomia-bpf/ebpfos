# Original sites and changed filemap packages

Question: can a retained changed version inherit the original's relaxed sites,
and does its emitted code keep the original lookup's boundary conditions?

Setup: the frozen c6426300d83284b1a41d6fc039ca20944912e017 kernel and retained
Native/AOT images. USECASE jobs2085/2086 and2088/2089 loaded the original and
five packages with verify-only/log15, 6144MiB, four vCPUs, four load workers,
60 CPU seconds and the existing 16MiB log buffer. Objects, load arguments,
program BTF and original normal controls came through Git. Nothing was built,
published or executed by this replay. Every worker records CC/LD/AR0/0/0.

Host job1185/trial1795419241066774206 ran the standalone existing obligations
entry on source09f5c5724b. Job1184/trial1795419240618320408 passed107 focused
controls in the existing pytest item, using existing reader binaries. The
population is59 package/receipt controls plus48 site/bytecode controls; the
earlier18 differential source controls remain separate. Both jobs return0.
The make-n preview contains only the Python control invocation. Raw earlier
diagnostics, including1176's serialized-errno parser error, remain retained.

| Package | Ordinary verifier, each image | Standalone report, each image | Evidence |
|---|---|---|---|
| Original against itself | verified | accepted | Identical submitted buffers/BTF; original-site inheritance is reflexive |
| memerr | verified | rejected | Normalized37/42 access folio._refcount with the value-tag condition missing; source-annotated reload comparison36 precedes acquisition attempt42 |
| scalar | verified | rejected | Normalized30 dereferences the lookup return at offset0 on the NULL/tagged arm; reload comparison46 precedes attempt52 |
| frame-overrun | rejected(-13) | rejected | Retained ordinary exporter control; verbose terminal is ENOSPC(-28), so its detailed trace is partial |
| uninit-slot | verified | rejected | Reload comparison39 precedes attempt45; actual stack reads are initialized |
| logic | verified | rejected | Second xas_load31 adds C/D relaxation sites and precedes attempt38 |

Totals: two accepted original self-comparisons and ten rejected changed
package/image comparisons. Eight changed comparisons receive source-contract
findings while two retain the ordinary verifier rejection. These are package
results, not five independently detected defect classes. Native and AOT agree
on every row. The source-annotated original comparison54 follows attempt34.

The retained uninit-slot program reads only stack ranges[-32,-25],[-56,-49]
and[-38,-38], all initialized. Its source snippet mentions `before`, but the
retained instructions contain no corresponding new uninitialized stack read.
The injected variants also share an agent base that already moved xas_reload
before folio_try_get. Its protocol finding therefore cannot be credited as
detection of the advertised uninitialized read. No object was regenerated to
change that observation.

Attribution: submitted buffers contain native-ABI markers expanded before
logging. Logged PCs belong to the kernel's normalized numeric listing, not
the submitted buffer or an ELF offset. The reader uses that observed listing
and its linfo, retaining unique unchanged-instruction attribution separately.
The complete roots emit C/D/E; loop revisits repeat notes. Deduplication gives
21 static option sites per image,42 total, including four sites in the two
partial frame logs. Every site has an instruction/source/path result or an
explicit unresolved reason in review-1185/sites.csv. Emitted notes do not
enumerate every relaxed use: option A's emitter records first use per
subprogram. No A/B note is attributed to these six roots.

F: pinned source has the field-access UAPI declaration and its two load-ABI
fields, with no executable consumer. The standalone write-set fallback is
used. The original BTF supplies a conditional folio view of xas_load's union
return; candidates omit struct folio. The external table supplies the view's
NULL/tag/retry premises and identifies the original _refcount field at52/4.
It adds neither BTF nor checks to the image. Observed source expressions plus
numeric comparison opcodes identify inlined reload completion; a reference
CMPXCHG is only an acquisition attempt. Their CFG-order witness is a necessary
contract-order finding, not a proof of path feasibility, successful reference
acquisition, release pairing, RCU lifetime or retry termination.

Unresolved memory aliases, opaque stack-argument calls and complete protocol
proofs remain in each report even when an independent finding rejects its
package. The two identical-original acceptances exercise inheritance, not an
independent safety proof of Linux. The report changes no admission decision.
The artifact is manual, outside image-link, tree.mk, perf.mk and the queue.

Conclusion: the retained packages support the five per-version report rows
above, with the uninit artifact discrepancy explicit. Item19(a), F source
inspection and the first source-derived boundary table are reported. The
2098-entry original-self population, legitimate replacement families and
real-fix changed-line note deltas still need their retained inputs/replays.

Follow-up tooling is ready in d5964c8108. The original-self reader uses
1971's existing diagnostics and actual selected ELF/BTF; incomplete verbose
logs stay distinct from normal controls. The real-fix replay reuses the
existing retained request selector, preserving each pair/half/TU variant and
missing maps. Seven function tables record original source premises outside
the image. The note-delta reader requires complete logs and unique source
statements to align projected debug coordinates to actual fix lines; it
counts requested pairs separately from TU variants. Missing source namespace,
original capture or possible original-site correspondence remains open.

Job1192/trial1795420221254850762 passes113 controls:59 package/receipt plus54
site/bytecode/retained-reader controls, still the same pytest item. All worker
and make-n CC/LD/AR counts are0/0/0. Job1187's missing-status regression and
its raw failure are preserved;1188 passes after the fix. Real-record
regression1191/trial1795420081018748051 returns0 and keeps1185's two accepted
original comparisons, ten changed rejections and every rejection class.
That run tested a13ff1c5da before rebase, published as1b0571065b. No new KVM
run or image operation was performed here. Complete commands and exact
retained data requests are in handoff.md; (b)/(c) counts remain pending.
