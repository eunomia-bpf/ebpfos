# What hints can and cannot fix in the open-boundary census

Through published batch **268**: **17,216/20,965 completed;9,502 compiled;4,051 own-body admitted;5,451 compiled without own-body admission**. Every such original is in the numbered [per-function CSVs](functions-01.csv),with exact saved stop,own/load PC,subprogram,stage,classification reason and owning lane. [Snapshot](snapshot.csv),[all updates](rounds.csv). Compiler`95c4f4e871d4d367fbe94ce23d12458c02292843`;image/configuration/limits are those of the unchanged active census. No compiler or KVM is run by this report.

| Group | Current first stops | Only this group observed* | Also another group in historical checks* | Owners |
|---|---:|---:|---:|---|
| hint-able | 2,363 | 2,359 | 4 | U:1693;V:670 |
| not hint-able | 2,721 | 2,717 | 4 | P:1479;P/V:196;P/WK:130;SC:26;U:523;V:262;WK/V:105 |
| unknown | 367 | 366 | 1 | U:47;V:320 |

*“Only observed” is a statement about saved evidence,not proof that this is the function's sole remaining blocker. All functions stop at a first failing obligation;unvisited instructions and unexamined bodies remain censored. Proven exclusive-blocker counts are **unmeasured for all three groups**,not zero. Historical checks use separate compiler/image/entry recipes;they identify observed masking and mixed obligations,not a causal change in the current program. The longitudinal supplement is limited to committed`experiments/proto/archive/typed-memory/*/changed-bodies.csv`tables;it is not an exhaustive search of all past experiments. Every current unverified census function is classified regardless of historical coverage. [Group counts](groups.csv),[lane totals](lanes.csv),[historical changed-stop chains](historical-stop-chains-01.csv),[counted transitions](masking-summary.csv). This selected historical population cannot supply an unbiased success-rate multiplier. [Semantic normalization readback](../wk-open-image-hint-triage-20261017/semantic-normalization-readback.csv) checks the same4676 batch221 originals:316 labels and0 owners change after removing incidental symbol/type-driven lock categories,with0 group or verdict changes. [Every correction](../wk-open-image-hint-triage-20261017/semantic-normalization.csv);the earlier source/tables remain compressed.

[Actual argument/caller triage](producer-triage.csv) inspects792 saved STRUCT-pointee, generic caller or possibly-NULL stops. 269 receive a proved actual frame pointer at a native call and move unknown→not hint-able(P):local pointer-bearing record transport needs ABI/code shape work. 130 have an executed immediate-zero argument at the failing native call and move hint-able→not hint-able(P/WK):a non-NULL hint would be false;repair the checked boundary composition. Generic caller refusals additionally retain their immediately preceding executed-call explanation. Address-space/object representation and argument ABI failures stay separate from conditional range/permission facts;ambiguous type candidates remain unknown. No load-driver PC becomes an own-body PC. `expected=fp` means frame pointer(P/V),while `expected pointer to func` remains callback linkage(SC). This changes0 compilation,verdict,PC or link flags. Topological listings,prototype preambles and stale argument states supply no evidence. [Earlier same-batch readback](../wk-open-image-hint-triage-20261017/producer-triage-readback.csv) retains the initial99 corrections;the [caller/frame readback](../wk-entry-contract-triage-20261018/analysis.md) records the next complete saved-log analysis.

## hint-able: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| ownership: # must be referenced or trusted | 733 | U | 733/0 |
| pointer_provenance: # invalid mem access 'scalar' | 344 | U | 344/0 |
| other: pointer store: destination is not writable | 200 | U | 200/0 |
| offset_bounds: math between percpu_untrusted_ptr_ pointer and register with unbounded min value is not al | 149 | V | 149/0 |
| memory_bounds: invalid access to memory, mem_size=# off=# size=# | 145 | V | 145/0 |
| btf_metadata: pointer store: stored value is not a BTF pointer | 105 | U | 105/0 |
| other: # cannot write into rdonly_untrusted_mem | 92 | U | 92/0 |
| memory_write_authority: write into map forbidden, value_size=# off=# size=# | 87 | U | 87/0 |
| field_authority: pointer store: field authority missing for func## type=# off=# size=# | 83 | U | 83/0 |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 80 | V | 0/80 |

## not hint-able: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee UNKNOWN] | 521 | P | 521/0 |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# [pointee UNKNOWN] | 328 | P | 0/328 |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee STRUCT] | 269 | P | 269/0 |
| other: # type=scalar expected=fp | 196 | P/V | 156/40 |
| typed_pointer_offset: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 161 | U | 161/0 |
| pointer_provenance: Possibly NULL pointer passed to trusted arg# | 130 | P/WK | 130/0 |
| unresolved_symbol: unresolved extern or call binding | 119 | P | 0/119 |
| memory_bounds: access beyond BTF type bounds | 115 | U | 115/0 |
| caller_contract: BTF object/offset requirement not met | 97 | WK/V | 0/97 |
| other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 87 | V | 0/87 |

## unknown: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee STRUCT] | 172 | V | 172/0 |
| caller_contract: ambiguous BTF type candidates | 44 | V | 0/44 |
| other: pointer store: stored value is untrusted or expired | 32 | U | 32/0 |
| native_argument: kernel function <symbol> args## expected pointer to STRUCT raw_spinlock but # has a pointe | 27 | V | 27/0 |
| other: # is not a scalar | 21 | V | 9/12 |
| btf_metadata: pointer store: incompatible BTF pointee | 15 | U | 15/0 |
| other: # type=rdonly_percpu_untrusted_mem expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_p | 13 | V | 13/0 |
| caller_contract: BTF type candidate matching failure | 10 | V | 0/10 |
| no_diagnostic | 9 | V | 9/0 |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee UNION] | 7 | V | 7/0 |

## Ceiling and what remains unknown

**Hint ceiling: at most2,363 additional own-body admissions among the classified hint-able frontier**,or at most6,414/9,502 own admissions including those already admitted,conditional on every required fact being valid,proved and transported,and no later non-hint-able stop. This is an optimistic conditional ceiling,not an expected gain. It would be incorrect to say all2,363 would verify. The data provides no positive guaranteed gain:the defensible range is0..2,363. If every unknown also turns out hint-able,the looser additional ceiling is2,730. [Ceiling scenarios](ceiling.csv).

This accounts for sequential masking by leaving downstream outcomes unknown rather than summing past hint gains or declaring exclusive blockers. The saved paired experiments show real NULL→callback ABI,range/code shape→write-authority,andNULL→untrusted/expired transitions,including advances with zero admissions. The “only observed” column is useful for prioritization but is not substituted for the upper bound;old non-hint-able stops may already be fixed in today's different recipe. The remaining experiment is matched staged discharge of actual proved facts and re-verification of each newly exposed stop,without weakening checks or changing budgets.

Hint-able means the *check asks for a fact*:valid non-NULL phase,bounds/extent/alignment,live trusted typed value,or legitimate write ownership. It does not mean the fact is true or that an unchecked annotation is allowed. All initialization,writers,aliases,publication,bulk effects and lifetime must justify it;intentional NULL,expired values and genuinely read-only storage still refuse. Symbolic/negative BTF offsets,partial pointer-member operations,opaque/prototype/callback ABIs and missing native bindings require representation,dispatch,contract or code-shape work and are not counted as mere bounds/type hints. A STRUCT scalar-pointee error remains unknown until its actual producer distinguishes typed incoming objects from stack/transport obligations. Untrusted-or-expired and incompatible-pointee stops likewise retain triage.

There are also **69 own-admitted originals whose complete load refuses elsewhere**,retained separately in [own-admitted/load-refused CSVs](own-admitted-load-refused-01.csv). They are not relabeled as failed own bodies or dropped from the full-load accounting. The headline denominator is compiled minus own-body admitted;complete-load and all-eBPF closure remain separate. Neither this ceiling nor native-set satisfaction establishes a replaceable closure or a new linked function.

Raw source:`results/wk-open-image-20261018T152115Z/batches/NNNN/per-function.jsonl.gz`,with the published named-body audits and saved KVM triplets. Compressed projections are under`results/wk-open-image-20261018T152115Z/hint-triage/`;canonical IR/BTF/images are neither copied nor modified. Numbered data CSVs remain≤1MB. The watcher includes each newly published batch and publishes explicit paths;this is receipt analysis,not another coverage epoch. The [initial independent data readback](../wk-open-image-hint-triage-20261017/initial-readback.csv) checks all4,635 originals through batch220 against their exact saved stop and own PC;four host test methods protect opaque ABI versus hint facts,normalization,unchecked-body PCs,relative paths and the separate full-load-only cohort. Raw host controls/readback remain under`hint-triage/`. The first CLI reader stopped before publication on relative-versus-absolute path spelling;`hint-triage-initial-path-error.txt.gz` retains that host refusal. Normalizing the reader input changes0 verdicts.
