# Current scheduler compiled-to-link gap

Raw: `results/wk-open-image-20261019T194106Z/scheduler-current-gap.json.gz`. All827 scheduler functions have current saved verdicts on compiler6d05236c6479e21f4c52bbb7d2548ac6862e1adb,aa8331 L1 image,4CPU/4GiB,unchanged1M/inherited2048-subprogram cap. This is a receipt join,not another compiler/KVM run orlink attempt.

641 compile,336 own bodies and336 complete loads admit. Of299 scheduler names in the historical checked union,273 compile in this current artifact context. **368 compiled names lack a checked link in the union**,including76 current complete admissions. Linked names that do not compile here remain backed by other source/image cohorts;this join neither invalidates them norclaims them verified onthis image. [All names](functions.csv),[counts](counts.csv).

| Normalized cause alone | Functions | Owner |
|---|---:|---|
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 90 | V |
| historical link refusal: entry_check | 43 | RT/P |
| ownership: # must be referenced or trusted | 33 | U |
| other: # type=scalar expected=fp | 20 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 18 | V |
| historical link refusal: missing_native_entry | 18 | RT/P |
| other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 12 | V |
| other: pointer store: destination is not writable | 12 | V |
| assembly: inline asm | 0 | P |
| codegen: unimplemented opcode | 0 | U |
| dependency not compiled | 0 | P/U/V/SC |

[Every cause](classes.csv) isranked without idiom cross-products. [Details](reason-breakdown.csv) keep individual entry-contract reasons below their class. Historical RT entry/missing-native/runtime refusals are visibly labeled:they describe separate prior artifacts,not a fresh refusal ofthe current admitted object. Missing-native bodies stay separate andreceive no independent link credit through inlining. This doesnot replace real entry execution,source equivalence orper-call cost.

The refreshed join uses the common numbered-table reader:the running census has retired its flat delta/functions.csv after crossing1MB. [Actual pagination readback](pagination-readback.csv) covers both existing parts/all827 scheduler names. The newly checked PELT name moves compiled/unlinked369→368 andcurrent complete/unlinked77→76,without changing the frozen641/336/336 admission counts. Raw host receipt:`results/wk-open-image-20261019T194106Z/scheduler-pagination-readback.json.gz`. No compiler,guest,admission orlink isrerun.
