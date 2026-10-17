# What hints can and cannot fix in the open-boundary census

Through published batch **229**: **14,720/20,965 completed;8,362 compiled;3,444 own-body admitted;4,918 compiled without own-body admission**. Every such original is in the numbered [per-function CSVs](functions-01.csv),with exact saved stop,own/load PC,subprogram,stage,classification reason and owning lane. [Snapshot](snapshot.csv),[all updates](rounds.csv). Compiler`d3897b148618d797a1f1fd06f23584cb01192fb6`;image/configuration/limits are those of the unchanged active census. No compiler or KVM is run by this report.

| Group | Current first stops | Only this group observed* | Also another group in historical checks* | Owners |
|---|---:|---:|---:|---|
| hint-able | 2,019 | 2,016 | 3 | U:1517;V:502 |
| not hint-able | 2,407 | 2,402 | 5 | P:1619;SC:123;U:450;V:215 |
| unknown | 492 | 491 | 1 | U:44;V:448 |

*“Only observed” is a statement about saved evidence,not proof that this is the function's sole remaining blocker. All functions stop at a first failing obligation;unvisited instructions and unexamined bodies remain censored. Proven exclusive-blocker counts are **unmeasured for all three groups**,not zero. Historical checks use separate compiler/image/entry recipes;they identify observed masking and mixed obligations,not a causal change in the current program. The longitudinal supplement is limited to committed`experiments/proto/archive/typed-memory/*/changed-bodies.csv`tables;it is not an exhaustive search of all past experiments. Every current unverified census function is classified regardless of historical coverage. [Group counts](groups.csv),[lane totals](lanes.csv),[historical changed-stop chains](historical-stop-chains-01.csv),[counted transitions](masking-summary.csv). This selected historical population cannot supply an unbiased success-rate multiplier. [Semantic normalization readback](semantic-normalization-readback.csv) checks the same4676 batch221 originals:316 labels and0 owners change after removing incidental symbol/type-driven lock categories,with0 group or verdict changes. [Every correction](semantic-normalization.csv);the earlier source/tables remain compressed.

[Actual native-argument producer triage](producer-triage.csv) inspects the saved verbose call states for257 STRUCT-pointee stops. 100 receive a proved actual frame pointer at the failing native call and move unknown→not hint-able(P):local pointer-bearing record transport needs ABI/code shape work. This changes0 compilation,verdict,PC or link flags;unresolved producers remain unknown. Topological listings and earlier argument states alone supply no such evidence. [Same-batch readback](producer-triage-readback.csv) and [changed classifications](producer-triage-changes.csv) retain the initial99 corrections through batch225;five host methods refuse stale argument states,intervening calls and listings without actual validation. Earlier tables/reader remain compressed.

## hint-able: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| ownership: # must be referenced or trusted | 672 | U | 672/0 |
| pointer_provenance: # invalid mem access 'scalar' | 333 | U | 333/0 |
| other: pointer store: destination is not writable | 177 | U | 177/0 |
| pointer_provenance: Possibly NULL pointer passed to trusted arg# | 140 | V | 140/0 |
| memory_bounds: invalid access to memory, mem_size=# off=# size=# | 91 | V | 91/0 |
| field_authority: pointer store: field authority missing for func## type=# off=# size=# | 82 | U | 82/0 |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 75 | V | 0/75 |
| memory_write_authority: write into map forbidden, value_size=# off=# size=# | 71 | U | 71/0 |
| other: # cannot write into rdonly_untrusted_mem | 68 | U | 68/0 |
| btf_metadata: pointer store: stored value is not a BTF pointer | 52 | U | 52/0 |

## not hint-able: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# [pointee UNKNOWN] | 652 | P | 0/652 |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee UNKNOWN] | 458 | P | 458/0 |
| typed_pointer_offset: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 140 | U | 140/0 |
| unresolved_symbol: unresolved extern or call binding | 115 | P | 0/115 |
| other: # type=scalar expected=fp | 105 | SC | 68/37 |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee STRUCT] | 100 | P | 100/0 |
| other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 93 | V | 0/93 |
| memory_bounds: access beyond BTF type bounds | 92 | U | 92/0 |
| btf_prototype: arg## fixed memory cannot erase typed write authority | 74 | P | 1/73 |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# [pointee FUNC_PROTO] | 50 | P | 0/50 |

## unknown: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| btf_prototype: Caller passes invalid args into func## ('<symbol>') | 219 | V | 0/219 |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee STRUCT] | 157 | V | 157/0 |
| other: pointer store: stored value is untrusted or expired | 28 | U | 28/0 |
| native_argument: kernel function <symbol> args## expected pointer to STRUCT raw_spinlock but # has a pointe | 23 | V | 23/0 |
| other: # is not a scalar | 17 | V | 5/12 |
| btf_metadata: pointer store: incompatible BTF pointee | 16 | U | 16/0 |
| other: # type=rdonly_percpu_untrusted_mem expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_p | 10 | V | 10/0 |
| other: # type=scalar expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_ | 9 | V | 9/0 |
| no_diagnostic | 5 | V | 5/0 |
| pointer_provenance: # #-bit pointer arithmetic prohibited | 3 | V | 3/0 |

## Ceiling and what remains unknown

**Hint ceiling: at most2,019 additional own-body admissions among the classified hint-able frontier**,or at most5,463/8,362 own admissions including those already admitted,conditional on every required fact being valid,proved and transported,and no later non-hint-able stop. This is an optimistic conditional ceiling,not an expected gain. It would be incorrect to say all2,019 would verify. The data provides no positive guaranteed gain:the defensible range is0..2,019. If every unknown also turns out hint-able,the looser additional ceiling is2,511. [Ceiling scenarios](ceiling.csv).

This accounts for sequential masking by leaving downstream outcomes unknown rather than summing past hint gains or declaring exclusive blockers. The saved paired experiments show real NULL→callback ABI,range/code shape→write-authority,andNULL→untrusted/expired transitions,including advances with zero admissions. The “only observed” column is useful for prioritization but is not substituted for the upper bound;old non-hint-able stops may already be fixed in today's different recipe. The remaining experiment is matched staged discharge of actual proved facts and re-verification of each newly exposed stop,without weakening checks or changing budgets.

Hint-able means the *check asks for a fact*:valid non-NULL phase,bounds/extent/alignment,live trusted typed value,or legitimate write ownership. It does not mean the fact is true or that an unchecked annotation is allowed. All initialization,writers,aliases,publication,bulk effects and lifetime must justify it;intentional NULL,expired values and genuinely read-only storage still refuse. Symbolic/negative BTF offsets,partial pointer-member operations,opaque/prototype/callback ABIs and missing native bindings require representation,dispatch,contract or code-shape work and are not counted as mere bounds/type hints. A STRUCT scalar-pointee error remains unknown until its actual producer distinguishes typed incoming objects from stack/transport obligations. Untrusted-or-expired and incompatible-pointee stops likewise retain triage.

There are also **42 own-admitted originals whose complete load refuses elsewhere**,retained separately in [own-admitted/load-refused CSVs](own-admitted-load-refused-01.csv). They are not relabeled as failed own bodies or dropped from the full-load accounting. The headline denominator is compiled minus own-body admitted;complete-load and all-eBPF closure remain separate. Neither this ceiling nor native-set satisfaction establishes a replaceable closure or a new linked function.

Raw source:`results/wk-open-image-20261017T055349Z/batches/NNNN/per-function.jsonl.gz`,with the published named-body audits and saved KVM triplets. Compressed projections are under`results/wk-open-image-20261017T055349Z/hint-triage/`;canonical IR/BTF/images are neither copied nor modified. Numbered data CSVs remain≤1MB. The watcher includes each newly published batch and publishes explicit paths;this is receipt analysis,not another coverage epoch. The [initial independent data readback](initial-readback.csv) checks all4,635 originals through batch220 against their exact saved stop and own PC;four host test methods protect opaque ABI versus hint facts,normalization,unchecked-body PCs,relative paths and the separate full-load-only cohort. Raw host controls/readback remain under`hint-triage/`. The first CLI reader stopped before publication on relative-versus-absolute path spelling;`hint-triage-initial-path-error.txt.gz` retains that host refusal. Normalizing the reader input changes0 verdicts.
