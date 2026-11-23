# Retained composition and lifecycle evidence, 2026-11-23

Question: which of the ten loader-side obligations can the existing retained package maps, publication receipts and normal-verifier verdicts establish? This review corrects the initial all-open reports while preserving their 28 package/image/scope populations and raw records.

Setup: tested source commit ef920de28a, published after rebase as ab88255508; report publication e6b6256bbc (before rebase d11d1b458b). Manually invoked existing obligations.py, with captured producer entry maps and an explicitly reviewed historical state description. Kernel basis is c6426300d83284b1a41d6fc039ca20944912e017, the kernel recorded by M10 1812 and case2 1814/1815/1833/1861--1863, and pinned by the retained restored image. M10 AOT is 6,685,696 bytes, mtime1795245295036380412ns. Normal-verifier jobs1905--1909 load only, on the restored Native/AOT pair. map_create uses producer1963's actual one-entry text packages and the existing outer image-link route. These are historical cohorts, not a current locked binding snapshot. No image, Native, kernel, component or tool compilation or guest replay occurs in this review.

The new host package controls are job1170/trial1795410343074583867, 59/59 PASS, rc0; this is the previous49 plus10 receipt/correspondence controls, still one pytest item. Existing source controls18 remain the separate previously published population. Retained report job1171/trial1795410343532850965 returns0 with28 versions. Both workers and the manual make -n have CC/LD/AR0/0/0. Raw output stays in results/loader-obligations/controls-05 and retained-review-20261123-01. [Build evidence](build-evidence.json) identifies both queue receipts.

## Results

|Population|Reports|Discharged|Open|Refuted full obligations|
|---|---:|---:|---:|---:|
|M10, four components, Native/AOT, left/right|16|8|152|0|
|case2, five normal-verdict packages, Native/AOT|10|8|92|0|
|fixed map_create, Native/AOT|2|4|16|0|
|Total|28|20|260|0|

[Every obligation](report/results.csv) includes its exact missing records and model premise names. [The full report](report/report.json) retains matching and related evidence separately, with file/line references, assumptions and source revision. [Protocol parts](report/parts.csv) contain54 discharged,44 open and2 refuted subpremises. These parts overlap obligations and are not extra rows added to the280-obligation total.

|Version/image/scope|Discharged|Open|Refuted|
|---|---:|---:|---:|
|M10/alloc_pid/aot/left|2|8|0|
|M10/alloc_pid/aot/right|0|10|0|
|M10/alloc_pid/native/left|0|10|0|
|M10/alloc_pid/native/right|0|10|0|
|M10/filemap_get_entry/aot/left|2|8|0|
|M10/filemap_get_entry/aot/right|0|10|0|
|M10/filemap_get_entry/native/left|0|10|0|
|M10/filemap_get_entry/native/right|0|10|0|
|M10/inet_hash_connect/aot/left|2|8|0|
|M10/inet_hash_connect/aot/right|0|10|0|
|M10/inet_hash_connect/native/left|0|10|0|
|M10/inet_hash_connect/native/right|0|10|0|
|M10/loop_add/aot/left|2|8|0|
|M10/loop_add/aot/right|0|10|0|
|M10/loop_add/native/left|0|10|0|
|M10/loop_add/native/right|0|10|0|
|map_create-fixed-aot|2|8|0|
|map_create-fixed-native|2|8|0|
|case2-frame-overrun-normal-aot|0|10|0|
|case2-frame-overrun-normal-native|0|10|0|
|case2-logic-normal-aot|1|9|0|
|case2-logic-normal-native|1|9|0|
|case2-memerr-normal-aot|1|9|0|
|case2-memerr-normal-native|1|9|0|
|case2-scalar-normal-aot|1|9|0|
|case2-scalar-normal-native|1|9|0|
|case2-uninit-slot-normal-aot|1|9|0|
|case2-uninit-slot-normal-native|1|9|0|

For each M10 AOT-left candidate, verified_policy is discharged because its recorded request permits trusted publication; availability is discharged for its single declared package entry across the successful publication and restoration, under the recorded binding protocol and a well-formed original image. This is bounded entry availability, not a proof of complete image state or a future execution. Each map_create arm discharges the same two obligations. For case2 memerr/scalar/uninit-slot/logic on both arms, the ordinary verifier accepted every packaged entry: the code-verdict condition holds for any scope that requests it. This does not certify functional or shared-state safety. The frame-overrun code verdict is refuted (-13) on both arms; the full verified_policy row stays open because the normal-load-only cohort records no target scope policy. A recorded verified-only request would make that condition refuted. The trusted publisher skips the old --verified-only spelling, so a historical command-line flag or a receipt's verified label is not a verified-only policy.

## Per-obligation evidence and exact remaining records

|Obligation|Discharged/open|Retained facts and remaining record|
|---|---:|---|
|1 dependency_closure|0/28|Producer image.tsv roots exist. Need every unit's external callee/type-version closure, provider entries/types/depends_on, and preparation/commit rule revision for the actual scope. Target BTF IDs and linked counts do not provide this closure.|
|2 shared_effects|0/28|Existing comparator is retained. Need complete candidate/predecessor/co-running IR effect summaries and image ownership/alias contracts. Source changes and workload success are not a commutativity proof.|
|3 shared_invariants|0/28|Need exhaustive shared field/value writes and image authority plus every other version's invariant contract; names of fields alone grant neither authority nor preservation.|
|4 shared_layout|0/28|Need the actual shared-type closure and old/new recursive BTF sizes, alignment, member offsets/widths or an inverse migration. BTF slot-reader2043 resolves shmem_file_operations.splice_read to offset184/prototype1423 on each image; it describes that method slot, not every shared representation of these packages.|
|5 verified_policy|14/14|Eight normal accepted entry verdicts plus six trusted-permitted publication requests discharge their code-tier condition. Two rejected frame-overrun verdicts are explicit negative subpremises; the actual target policy for those normal-load cohorts is missing. Other M10 descriptions lack a matching candidate/scope request.|
|6 operation_boundary|0/28|Matching scoped receipts support task-boundary selection; global map_create supports stop_machine publication/instruction synchronization. Need complete operation, queued-work and callback decision IDs and inherited provider references. Timer completion/body stamps alone do not cover every continuation.|
|7 retirement|0/28|Protocol references and delayed ID lookups are recorded. Need release-time running/suspended old frames, all queued/callback target references, and retirement completion, rather than inferring emptiness from ENOENT or interpreting a retained ID as a fault.|
|8 unlink_order|0/28|Protocol leases retain their providers. Need all dependent-provider edges and actual per-provider unlink/release order, including dependencies outside the declared root.|
|9 rollback|0/28|Matching receipts restore the binding. The global protocol saves original slots/programs before publication; scoped detach restores rule fallback. Need disjoint journal members/revision/source_btf_id/program_id and old-version acceptance of every new shared poststate.|
|10 availability|6/22|The matching declared one-entry packages publish and restore with a loaded provider. Other rows need a matching package/image/scope completed receipt and declared entry coverage; the original image's well-formed/runnable state remains an explicit protocol assumption.|

Per-version exact producer paths and the corresponding raw cohort paths/required fields are in evidence.json and report/results.csv. For M10, the retained leaf is raw/components/four-scoped-20261121T074006/files/<phase>.transaction.json(.gz), with observations.json and guest-output.tar.gz as original containers. For case2, the analogous leaf is left-c0-0.transaction.json in each exact raw run selected in evidence.json; normal verdicts retain their exact verifications.json paths in the committed CSV. For map_create, each selected row's raw/files/map-create-publication.json contains the outer transaction. These remote raw folders are not present in this login's retained store; the review reads their committed extracts through Git. “Missing” here identifies the additional record absent from the exported evidence; it does not claim that an unexported remote archive lacks it.

## Protocol facts and correspondence

* M10 1812 has16 successful phase receipts. Four AOT-left candidate packages account for eight matching rounds in this review. The right generator publishes pair['image'], while all eight original right descriptions reference candidate files.json. Those rows therefore carry related baseline evidence and an explicit missing candidate-right receipt/baseline package correspondence, rather than a transferred discharge. The Native descriptions likewise receive no AOT execution transfer.
* The scoped path uses kernel_rule generation references and rule_tasks_plt task binding at return to user mode. Detach removes the rule and retains the original fallback. It is distinct from the global entry journal and text-poke path.
* The global path calls entry_prepare before entry_switch and retains the original locations/programs. text-poke-epoch runs its transaction through stop_machine with per-CPU instruction synchronization. Zero publication/restoration errors in matching map_create receipts establish that these operations completed under that protocol. This does not add a logical-operation or deferred-work scan.
* M10 reclamation has16 finite lookups after3s: eight IDs absent and eight present;12 phases return24,576 bytes and four loop_add phases retain their areas. The matched left rows are attached to retirement as observations. Neither ID result proves that every old frame or escaped callback has disappeared.
* Case2 1814 and1861--1863 contain eight completed scoped phases;1815 and1833 crash in filemap_get_entry, with no completed restoration or confinement result. Normal1905--1909 are a separate load-only cohort. The review retains those trusted outcomes as related evidence and does not transfer their scope/lifecycle state to the normal-load-only reports. In particular scalar's accepted code verdict coexists with a real trusted crash.
* map_create jobs2018--2021 and2034--2037 each record the outer entry linked/restored1, publication/restoration errors0, with trusted load. Child rc134 and inner operations errors -524/-1/-22 remain failures in their own rows. They are not outer publication errors or application completion. Historical live1832's table-only map_create load likewise is not the repaired package's text publication.

Limits: all discharged facts are conditional on faithful recorded protocol execution and a well-formed original image; they are not complete Lean history premises, a whole-image safety proof or authorization to publish a current state. Shared-state acceptance and escaped-work lifetime remain open. This correction changes reports only; image-link, build rules, perf rules, queue, verifier admission, frozen settings, design and published six-number measurements remain unchanged. The original28 all-open report outputs remain intact.

Conclusion: the retained evidence supplies20 full bounded obligation discharges and54 supported subpremises, with two explicit code-verdict failures. Only the requested whole ext4 and virtio-net upstream reports remain as external report inputs for item15. STOP.
