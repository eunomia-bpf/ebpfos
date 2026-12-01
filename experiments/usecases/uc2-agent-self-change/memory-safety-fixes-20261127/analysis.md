# Upstream memory-safety fix pairs, VERIFY2026-11-27

Coordinator17:19/17:20Z prioritizes RQ5 item12 before further agent versions.
The old103-pair set has no refused-before/admitted-after transition; this set
is selected by actual upstream OOB/null/freed-pointer bug evidence and image
definition membership,not by verifier outcome. Search/patch screening is
provenance/dependency work,not an admission result. Existing image31692
prepared definitions is the population; prefer item6 observed workloads.

Discovery49 candidates with Fixes tags and memory-bug message matches; all
actual pinned torvalds/linux patches retained. No duplicate commits from the
old103. Search is a selected corpus,not exhaustive Linux bug prevalence.
Initial projection records exposed a real direction defect: shared
project_files uses patch --batch,whose output says Unreversed patch detected!
Ignoring -R. The helper then labels the result reverse,swapping old/new when
current source is pre-fix. Kernel checkout status remained clean. Initial
raw projections remain retained and are invalid for before/after counts.

Fix uses existing GNU patch --force to respect the explicitly selected -R
or --forward direction,keeping existing zero fuzz. No new checker,gate,
verifier/provider change or image build. Rerun only this host projection
selection after the named defect; original103 raw/counts are not rewritten
or replayed. Function hunk labels and the lexical scanner are screening hints;
preprocessor branches can make spans ambiguous,which must be resolved from
actual changed source before selecting component roots.

## MS031 producer preflight

2087 completed rc0 on committed 73d5761c46: ext4_group_desc_csum old and
new each emit one actual entry through the same configured producer with
original=False and no source codegen exemptions. Source metadata retains
the changed checksum-size access. Package maps and objects remain under the
recorded persistent components path; receipt and preparation are retained
in producer-2087. This is production only, not ordinary admission or fault
detection. Next use the unchanged item19 normal verify-only replay on those
two objects, with no publication or execution.

## MS031 real verifier preflight

2089 (selected trial 1795805371296448515) completed rc0; existing site
review2093 also completed rc0. Both old and new ext4_group_desc_csum are
ordinary verified, load_error0, non-native sequence, with full untruncated
logs (83/82 processed instructions). This is both-admitted, not a detected
upstream fault. The pinned patch replaces mutable on-disk s_desc_size reads
with the cached sbi value for the crc16 tail length; the before-fix
callee read reported by KASAN is not rejected by this entry-level result.
Verifier option A/C/D notes remain in the full logs.

Report-only site results: old accepted reflexively; new OPEN, zero failures
and51 pending source/BTF/guard/write correspondence obligations. OPEN is
not an ordinary refusal or complete safety proof. No unsafe component was
attached, published or executed. preflight-2089 retains full guest archive,
serial, normal controls, submitted inputs, reports and queue resources;
ordinary-verdicts.csv records both rows. This preflight is a dependency of
the fixed40-pair matrix, not independent paper evidence. Proceed with the
other39 selected IDs through the same producer without repeating MS031.

## Remaining production and fixed matrix replay

2094/trial1795806324160587300 completed rc0. All selected40 pair IDs have
production records:34 commit/TU groups,65 produced halves and3 failed halves;
these correspond to77 emitted function entries out of80 selected halves,
including MS031's two completed preflight entries. MS006-new cannot compile
because inet_connection_sock.unhashed_state is absent in the configured
headers. MS039-old/new historical filemap_map_pages bodies have incompatible
API uses. Full frontend diagnostics and failures remain in producer-2094 and
producer-halves.csv. These are producer/API failures,not verifier refusals;
no replacement cases or source adaptations were introduced.

matrix-site-config.json selects the remaining75 actual function entries
through existing loader maps,excluding MS031. Existing CLI dry-run reports
one plan,75 entries and zero unavailable inputs. The unchanged item19
verify-only path uses6144MiB/4vCPU/4loadworkers/60s and verbose level15,as in
the real preflight. Run through tools.jobs --kvm --workstream VERIFY:
`prlimit --as=12884901888 -- python3 -m verifier.tools.componentizer.effects.sites replay --config experiments/usecases/uc2-agent-self-change/memory-safety-fixes-20261127/matrix-site-config.json --tree /workspaces/store/trees/edit-loop-native --out /workspaces/store/trees/edit-loop-native/raw/memory-safety-fixes-20261127/matrix-sites --image native`.

Production logs/metadata and queue receipts are retained in producer-2094;
full prepared package/IR/source artifacts remain in the persistent components
path named in producer-halves.csv (about830MB across the complete corpus).
No whole-image compilation,publication,execution or new check. Ordinary/site
results are pending; production and a dry-run establish no safety verdict.

## Full retained matrix result

The original remaining replay2098 completed rc0; all75 selected entries have
ordinary verdicts and unchanged-exporter controls. Including the two MS031
preflight entries once, the fixed40-pair corpus has80 selected halves:

| Outcome | Halves |
| --- | ---: |
| Ordinary rejected | 66 |
| Ordinary verified | 9 |
| Symbol-resolution infrastructure failure | 2 |
| Production failure | 3 |

| Paired ordinary outcome | Pairs |
| --- | ---: |
| Both rejected | 32 |
| Both verified | 4 |
| Old rejected, new verified | 1 |
| Old verified, new rejected | 0 |
| Both infrastructure failure | 1 |
| Production incomplete | 2 |

ordinary-verdicts.csv retains all80 halves, first diagnostic PC/source,
full diagnostic identity, processed instructions, direct/control errno,
entry abstract state, native-sequence flag, raw location and upstream commit.
paired-verdicts.csv retains all40 pairs and fault-correspondence reasons.
For accepted rows a last successful PC is not labeled a refusal PC. Printed
source comments refer to the configured projection, not automatically the
historical patch coordinates. MS026 prints xattr.c:0: its PC is retained but
exact source-line correspondence is unknown.

All77 emitted entries have full untruncated diagnostics, unambiguous submitted
captures and BPF_PROG_LOAD execution, with matching direct/control errno. This
is loading, not execution of the selected function. MS002-old/new resolve no
mm_init.__key and process zero instructions; they are not safety rejections.
MS006-new and MS039-old/new remain the three production/API failures, with
all original diagnostics preserved. No omitted half is counted as accepted
or as a detected bug.

The site report is separate:69 rejected,4 accepted,4 open across77 entries.
It is report-only and includes baseline-control/correspondence obligations;
its counts are not ordinary admission counts. In particular MS010-new is
ordinary verified but site rejected because the old baseline rejects.
Unchanged old-input acceptance is reflexive. Full reports/raw are retained.

### Transition and fault-location limit

The only raw refused-before/admitted-after pair is MS010 tcp_sk_exit_batch,
upstream647b81ddefc6364290e67bf33c89d54971f8995e. Old PC8 at projected
tcp_ipv4.c:3559 rejects a nullable list-derived R7+1048 hashinfo load before
inet_pernet_hashinfo_free. The upstream report identifies a concurrent
inet_twsk_kill use-after-free of ehash/hashinfo after purge misses a running
timer; the fix adds synchronize_net before freeing private hashinfo. The
observed nullable read is not that concurrent freed-memory use.

The actual generated entry abstraction also differs: old R1 is
trusted_ptr_list_head, fixed R1 is mem(sz=16); fixed list-derived values
become scalar and their dereferences are admitted, with C/D/E notes retained.
Both use original=False and no source codegen exemptions. This is an observed
input difference, not an isolated causal effect of the lifetime fix. No
fault-specific detection or equivalent-input safety improvement follows.

Both-admitted pairs are MS003 dup_task_struct, MS005 inet_csk_accept,
MS030 ext4_find_inline_entry and MS031 ext4_group_desc_csum. Three of the
nine verified halves (MS010-new and both MS030 halves) contain native
sequences; six are marked non-native sequence. Results concern these actual
submitted entry packages, not whole-source/callee safety. The32 both-refused
pairs diagnose earlier nullable/root/field/list accesses; per-pair reasons
identify the distinct independently reported fault. fault_site_refusal=no
means no matching fault refusal in the observed diagnostic, not proof that
the bug is universally undetectable or unreachable. Missing code-verifier
outcomes stay unknown, including the incomplete MS006 pair.

### Review and conclusion

Fresh independent review is retained in result-review.md. Its judgment is
incomplete for a full80-half code-verifier comparison, with all40 selected
pairs having terminal pipeline outcomes; the fault-specific hypothesis is
inconclusive. This is supporting evidence of a mechanism/selected-corpus
boundary, not a general safety proof, bug prevalence estimate or direct
thesis challenge. The fixed corpus spans27 commits/34 commit-TU groups;
multiple functions do not become independent bugs. Historical-body cases use
current configured surrounding headers. Initial direction-invalid projections
remain excluded and retained. No case was replaced after its outcome.

Original site review2099/trial1795806787170117432 and redundant report2100/
trial1795807074452205262 both completed rc0. Their selected requests, receipts,
resources and full report are retained in matrix-review. During continuation,
an additional identical report2101 was submitted without first finding those
completed jobs. It was stopped as redundant (receipt1, Pueue Killed); its
records remain, no site-review process remains, and no guest/producer/verifier
replay was repeated. The full report copy uses the same75 retained inputs. Reporters share the
output path;2101 also emitted a full compact summary near its stop, so the
last file writer is not attributed to2100. Its killed receipt remains a
failed wrapper outcome despite that summary. No extra run result is counted.

Return to the retained agent-loop work; do not repeat this matrix to alter its
outcome. No image/kernel/Native build, new check/grant, publication, unsafe
execution, timing cohort, tuning or paper change occurred in this result step.
