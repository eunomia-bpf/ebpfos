# What hints can and cannot fix in the open-boundary census

Through published batch **266**: **17,088/20,965 completed;9,447 compiled;4,012 own-body admitted;5,435 compiled without own-body admission**. Every such original is in the numbered [per-function CSVs](functions-01.csv),with exact saved stop,own/load PC,subprogram,stage,classification reason and owning lane. [Snapshot](snapshot.csv),[all updates](rounds.csv). Compiler`0e82342b36df1241dfc7a557d894679481837e02`;image/configuration/limits are those of the unchanged active census. No compiler or KVM is run by this report.

| Group | Current first stops | Only this group observed* | Also another group in historical checks* | Owners |
|---|---:|---:|---:|---|
| hint-able | 2,373 | 2,369 | 4 | U:1719;V:654 |
| not hint-able | 2,663 | 2,659 | 4 | P:1471;P/V:200;P/WK:128;SC:26;U:476;V:257;WK/V:105 |
| unknown | 399 | 398 | 1 | U:53;V:346 |

*“Only observed” is a statement about saved evidence,not proof that this is the function's sole remaining blocker. All functions stop at a first failing obligation;unvisited instructions and unexamined bodies remain censored. Proven exclusive-blocker counts are **unmeasured for all three groups**,not zero. Historical checks use separate compiler/image/entry recipes;they identify observed masking and mixed obligations,not a causal change in the current program. The longitudinal supplement is limited to committed`experiments/proto/archive/typed-memory/*/changed-bodies.csv`tables;it is not an exhaustive search of all past experiments. Every current unverified census function is classified regardless of historical coverage. [Group counts](groups.csv),[lane totals](lanes.csv),[historical changed-stop chains](historical-stop-chains-01.csv),[counted transitions](masking-summary.csv). This selected historical population cannot supply an unbiased success-rate multiplier. [Semantic normalization readback](../wk-open-image-hint-triage-20261017/semantic-normalization-readback.csv) checks the same4676 batch221 originals:316 labels and0 owners change after removing incidental symbol/type-driven lock categories,with0 group or verdict changes. [Every correction](../wk-open-image-hint-triage-20261017/semantic-normalization.csv);the earlier source/tables remain compressed.

[Actual argument/caller triage](producer-triage.csv) inspects790 saved STRUCT-pointee, generic caller or possibly-NULL stops. 264 receive a proved actual frame pointer at a native call and move unknown→not hint-able(P):local pointer-bearing record transport needs ABI/code shape work. 128 have an executed immediate-zero argument at the failing native call and move hint-able→not hint-able(P/WK):a non-NULL hint would be false;repair the checked boundary composition. Generic caller refusals additionally retain their immediately preceding executed-call explanation. Address-space/object representation and argument ABI failures stay separate from conditional range/permission facts;ambiguous type candidates remain unknown. No load-driver PC becomes an own-body PC. `expected=fp` means frame pointer(P/V),while `expected pointer to func` remains callback linkage(SC). This changes0 compilation,verdict,PC or link flags. Topological listings,prototype preambles and stale argument states supply no evidence. [Earlier same-batch readback](../wk-open-image-hint-triage-20261017/producer-triage-readback.csv) retains the initial99 corrections;the [caller/frame readback](../wk-entry-contract-triage-20261018/analysis.md) records the next complete saved-log analysis.

## hint-able: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| ownership: # must be referenced or trusted | 748 | U | 748/0 |
| pointer_provenance: # invalid mem access 'scalar' | 307 | U | 307/0 |
| other: pointer store: destination is not writable | 200 | U | 200/0 |
| memory_write_authority: write into map forbidden, value_size=# off=# size=# | 169 | U | 169/0 |
| offset_bounds: math between percpu_untrusted_ptr_ pointer and register with unbounded min value is not al | 149 | V | 149/0 |
| memory_bounds: invalid access to memory, mem_size=# off=# size=# | 141 | V | 141/0 |
| btf_metadata: pointer store: stored value is not a BTF pointer | 101 | U | 101/0 |
| other: # cannot write into rdonly_untrusted_mem | 92 | U | 92/0 |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 78 | V | 0/78 |
| field_authority: pointer store: field authority missing for func## type=# off=# size=# | 52 | U | 52/0 |

## not hint-able: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee UNKNOWN] | 514 | P | 514/0 |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# [pointee UNKNOWN] | 338 | P | 0/338 |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee STRUCT] | 264 | P | 264/0 |
| other: # type=scalar expected=fp | 200 | P/V | 160/40 |
| pointer_provenance: Possibly NULL pointer passed to trusted arg# | 128 | P/WK | 128/0 |
| typed_pointer_offset: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 125 | U | 125/0 |
| unresolved_symbol: unresolved extern or call binding | 118 | P | 0/118 |
| memory_bounds: access beyond BTF type bounds | 112 | U | 112/0 |
| caller_contract: BTF object/offset requirement not met | 97 | WK/V | 0/97 |
| other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 83 | V | 0/83 |

## unknown: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee STRUCT] | 187 | V | 187/0 |
| caller_contract: ambiguous BTF type candidates | 44 | V | 0/44 |
| other: # is not a scalar | 34 | V | 22/12 |
| other: pointer store: stored value is untrusted or expired | 33 | U | 33/0 |
| native_argument: kernel function <symbol> args## expected pointer to STRUCT raw_spinlock but # has a pointe | 27 | V | 27/0 |
| btf_metadata: pointer store: incompatible BTF pointee | 20 | U | 20/0 |
| other: # type=rdonly_percpu_untrusted_mem expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_p | 13 | V | 13/0 |
| no_diagnostic | 9 | V | 9/0 |
| caller_contract: BTF type candidate matching failure | 7 | V | 0/7 |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee UNION] | 5 | V | 5/0 |

## Ceiling and what remains unknown

**Hint ceiling: at most2,373 additional own-body admissions among the classified hint-able frontier**,or at most6,385/9,447 own admissions including those already admitted,conditional on every required fact being valid,proved and transported,and no later non-hint-able stop. This is an optimistic conditional ceiling,not an expected gain. It would be incorrect to say all2,373 would verify. The data provides no positive guaranteed gain:the defensible range is0..2,373. If every unknown also turns out hint-able,the looser additional ceiling is2,772. [Ceiling scenarios](ceiling.csv).

This accounts for sequential masking by leaving downstream outcomes unknown rather than summing past hint gains or declaring exclusive blockers. The saved paired experiments show real NULL→callback ABI,range/code shape→write-authority,andNULL→untrusted/expired transitions,including advances with zero admissions. The “only observed” column is useful for prioritization but is not substituted for the upper bound;old non-hint-able stops may already be fixed in today's different recipe. The remaining experiment is matched staged discharge of actual proved facts and re-verification of each newly exposed stop,without weakening checks or changing budgets.

Hint-able means the *check asks for a fact*:valid non-NULL phase,bounds/extent/alignment,live trusted typed value,or legitimate write ownership. It does not mean the fact is true or that an unchecked annotation is allowed. All initialization,writers,aliases,publication,bulk effects and lifetime must justify it;intentional NULL,expired values and genuinely read-only storage still refuse. Symbolic/negative BTF offsets,partial pointer-member operations,opaque/prototype/callback ABIs and missing native bindings require representation,dispatch,contract or code-shape work and are not counted as mere bounds/type hints. A STRUCT scalar-pointee error remains unknown until its actual producer distinguishes typed incoming objects from stack/transport obligations. Untrusted-or-expired and incompatible-pointee stops likewise retain triage.

There are also **64 own-admitted originals whose complete load refuses elsewhere**,retained separately in [own-admitted/load-refused CSVs](own-admitted-load-refused-01.csv). They are not relabeled as failed own bodies or dropped from the full-load accounting. The headline denominator is compiled minus own-body admitted;complete-load and all-eBPF closure remain separate. Neither this ceiling nor native-set satisfaction establishes a replaceable closure or a new linked function.

Raw source:`results/wk-open-image-20261019T033119Z/batches/NNNN/per-function.jsonl.gz`,with the published named-body audits and saved KVM triplets. Compressed projections are under`results/wk-open-image-20261019T033119Z/hint-triage/`;canonical IR/BTF/images are neither copied nor modified. Numbered data CSVs remain≤1MB. The watcher includes each newly published batch and publishes explicit paths;this is receipt analysis,not another coverage epoch. The [initial independent data readback](../wk-open-image-hint-triage-20261017/initial-readback.csv) checks all4,635 originals through batch220 against their exact saved stop and own PC;four host test methods protect opaque ABI versus hint facts,normalization,unchecked-body PCs,relative paths and the separate full-load-only cohort. Raw host controls/readback remain under`hint-triage/`. The first CLI reader stopped before publication on relative-versus-absolute path spelling;`hint-triage-initial-path-error.txt.gz` retains that host refusal. Normalizing the reader input changes0 verdicts.
