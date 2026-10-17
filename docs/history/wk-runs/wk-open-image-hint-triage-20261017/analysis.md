# What hints can and cannot fix in the open-boundary census

Through published batch **221**: **14,208/20,965 completed;8,048 compiled;3,372 own-body admitted;4,676 compiled without own-body admission**. Every such original is in the numbered [per-function CSVs](functions-01.csv),with exact saved stop,own/load PC,subprogram,stage,classification reason and owning lane. [Snapshot](snapshot.csv),[all updates](rounds.csv). Compiler`d3897b148618d797a1f1fd06f23584cb01192fb6`;image/configuration/limits are those of the unchanged active census. No compiler or KVM is run by this report.

| Group | Current first stops | Only this group observed* | Also another group in historical checks* | Owners |
|---|---:|---:|---:|---|
| hint-able | 1,901 | 1,898 | 3 | U:1430;V:471 |
| not hint-able | 2,227 | 2,222 | 5 | P:1476;SC:120;U:429;V:202 |
| unknown | 548 | 547 | 1 | U:44;V:504 |

*“Only observed” is a statement about saved evidence,not proof that this is the function's sole remaining blocker. All functions stop at a first failing obligation;unvisited instructions and unexamined bodies remain censored. Proven exclusive-blocker counts are **unmeasured for all three groups**,not zero. Historical checks use separate compiler/image/entry recipes;they identify observed masking and mixed obligations,not a causal change in the current program. The longitudinal supplement is limited to committed`experiments/proto/archive/typed-memory/*/changed-bodies.csv`tables;it is not an exhaustive search of all past experiments. Every current unverified census function is classified regardless of historical coverage. [Group counts](groups.csv),[lane totals](lanes.csv),[historical changed-stop chains](historical-stop-chains-01.csv),[counted transitions](masking-summary.csv). This selected historical population cannot supply an unbiased success-rate multiplier. [Semantic normalization readback](semantic-normalization-readback.csv) checks the same4676 batch221 originals:316 labels and0 owners change after removing incidental symbol/type-driven lock categories,with0 group or verdict changes. [Every correction](semantic-normalization.csv);the earlier source/tables remain compressed.

## hint-able: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| ownership: # must be referenced or trusted | 634 | U | 634/0 |
| pointer_provenance: # invalid mem access 'scalar' | 311 | U | 311/0 |
| other: pointer store: destination is not writable | 174 | U | 174/0 |
| pointer_provenance: Possibly NULL pointer passed to trusted arg# | 136 | V | 136/0 |
| memory_bounds: invalid access to memory, mem_size=# off=# size=# | 85 | V | 85/0 |
| field_authority: pointer store: field authority missing for func## type=# off=# size=# | 77 | U | 77/0 |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 71 | V | 0/71 |
| other: # cannot write into rdonly_untrusted_mem | 66 | U | 66/0 |
| memory_write_authority: write into map forbidden, value_size=# off=# size=# | 59 | U | 59/0 |
| other: # type=untrusted_ptr_or_null_ expected=ptr_, trusted_ptr_, rcu_ptr_ | 51 | U | 0/51 |

## not hint-able: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# [pointee UNKNOWN] | 637 | P | 0/637 |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee UNKNOWN] | 454 | P | 454/0 |
| typed_pointer_offset: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 140 | U | 140/0 |
| unresolved_symbol: unresolved extern or call binding | 114 | P | 0/114 |
| other: # type=scalar expected=fp | 102 | SC | 66/36 |
| memory_bounds: access beyond BTF type bounds | 90 | U | 90/0 |
| other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 87 | V | 0/87 |
| btf_prototype: arg## fixed memory cannot erase typed write authority | 61 | P | 1/60 |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# [pointee FUNC_PROTO] | 49 | P | 0/49 |
| native_argument: kernel function <symbol> args## pointer type UNKNOWN  is not supported | 49 | P | 49/0 |

## unknown: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee STRUCT] | 231 | V | 231/0 |
| btf_prototype: Caller passes invalid args into func## ('<symbol>') | 203 | V | 0/203 |
| other: pointer store: stored value is untrusted or expired | 28 | U | 28/0 |
| native_argument: kernel function <symbol> args## expected pointer to STRUCT raw_spinlock but # has a pointe | 23 | V | 23/0 |
| other: # is not a scalar | 17 | V | 5/12 |
| btf_metadata: pointer store: incompatible BTF pointee | 16 | U | 16/0 |
| other: # type=rdonly_percpu_untrusted_mem expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_p | 10 | V | 10/0 |
| other: # type=scalar expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_ | 9 | V | 9/0 |
| no_diagnostic | 3 | V | 3/0 |
| pointer_provenance: # #-bit pointer arithmetic prohibited | 3 | V | 3/0 |

## Ceiling and what remains unknown

**Hint ceiling: at most1,901 additional own-body admissions among the classified hint-able frontier**,or at most5,273/8,048 own admissions including those already admitted,conditional on every required fact being valid,proved and transported,and no later non-hint-able stop. This is an optimistic conditional ceiling,not an expected gain. It would be incorrect to say all1,901 would verify. The data provides no positive guaranteed gain:the defensible range is0..1,901. If every unknown also turns out hint-able,the looser additional ceiling is2,449. [Ceiling scenarios](ceiling.csv).

This accounts for sequential masking by leaving downstream outcomes unknown rather than summing past hint gains or declaring exclusive blockers. The saved paired experiments show real NULL→callback ABI,range/code shape→write-authority,andNULL→untrusted/expired transitions,including advances with zero admissions. The “only observed” column is useful for prioritization but is not substituted for the upper bound;old non-hint-able stops may already be fixed in today's different recipe. The remaining experiment is matched staged discharge of actual proved facts and re-verification of each newly exposed stop,without weakening checks or changing budgets.

Hint-able means the *check asks for a fact*:valid non-NULL phase,bounds/extent/alignment,live trusted typed value,or legitimate write ownership. It does not mean the fact is true or that an unchecked annotation is allowed. All initialization,writers,aliases,publication,bulk effects and lifetime must justify it;intentional NULL,expired values and genuinely read-only storage still refuse. Symbolic/negative BTF offsets,partial pointer-member operations,opaque/prototype/callback ABIs and missing native bindings require representation,dispatch,contract or code-shape work and are not counted as mere bounds/type hints. A STRUCT scalar-pointee error remains unknown until its actual producer distinguishes typed incoming objects from stack/transport obligations. Untrusted-or-expired and incompatible-pointee stops likewise retain triage.

There are also **42 own-admitted originals whose complete load refuses elsewhere**,retained separately in [own-admitted/load-refused CSVs](own-admitted-load-refused-01.csv). They are not relabeled as failed own bodies or dropped from the full-load accounting. The headline denominator is compiled minus own-body admitted;complete-load and all-eBPF closure remain separate. Neither this ceiling nor native-set satisfaction establishes a replaceable closure or a new linked function.

Raw source:`results/wk-open-image-20261017T055349Z/batches/NNNN/per-function.jsonl.gz`,with the published named-body audits and saved KVM triplets. Compressed projections are under`results/wk-open-image-20261017T055349Z/hint-triage/`;canonical IR/BTF/images are neither copied nor modified. Numbered data CSVs remain≤1MB. The watcher includes each newly published batch and publishes explicit paths;this is receipt analysis,not another coverage epoch. The [initial independent data readback](initial-readback.csv) checks all4,635 originals through batch220 against their exact saved stop and own PC;four host test methods protect opaque ABI versus hint facts,normalization,unchecked-body PCs,relative paths and the separate full-load-only cohort. Raw host controls/readback remain under`hint-triage/`. The first CLI reader stopped before publication on relative-versus-absolute path spelling;`hint-triage-initial-path-error.txt.gz` retains that host refusal. Normalizing the reader input changes0 verdicts.
