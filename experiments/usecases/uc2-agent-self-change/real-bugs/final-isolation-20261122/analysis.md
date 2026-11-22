# Real-fix versions on the final isolation verifier

Question: what does normal BPF_PROG_LOAD decide for the retained before/after objects of all103 requested real Linux fixes?

Setup: frozen04-isolation kernel c6426300d8 and its restored Native image, with the same6144MiB guest,4 load workers and60CPU-second limit. Producer1942/trial1795333635984954429 loads the retained objects without attaching or executing them. Reader1972/trial1795350927939134207 joins the existing retained plan and origin map to saved diagnostics. Both return0 and both worker CC/LD/AR counts are0/0/0. No source, image, tool, kernel or Native was rebuilt. [Configuration](config.json) names all raw inputs.

| Unit | Version | Verified | Rejected | Load infrastructure | Incomplete | Unrecorded | Total |
|---|---|---:|---:|---:|---:|---:|---:|
|Requested version slot|old|11|35|29|6|22|103|
|Requested version slot|new|11|28|37|5|22|103|
|Translation-unit entry variant|old|11|38|29|6|0|84|
|Translation-unit entry variant|new|11|28|40|5|0|84|

All206 slots remain in [slots.csv](slots.csv) and all103 pairs in [pairs.csv](pairs.csv).162 slots had retained inputs;44 had no retained object. The162 available slots expand into168 entry variants because a slot can have multiple historical translation-unit packages. All168 origin keys join168 diagnostics, with0 unmatched diagnostics. Entry variants are additional compilation contexts, not extra requested fixes. Each slot's variants agree on status in this cohort.

Eleven pairs verify on both versions,26 pairs reject on both,28 pairs have infrastructure errors on both,5 are incomplete on both,22 lack both retained inputs,9 change from rejection to infrastructure error,1 changes from infrastructure error to rejection, and1 from incomplete to rejection. No observed pair has an old refusal and a new acceptance. This is an observation of the retained representations, not a defect-selective catch rate.

The69 entry-variant infrastructure errors include imports such as `.str.259.9074` that the final Native symbol resolver cannot find. The11 incomplete loads preserve their original status. These80 variants and the44 missing slots stay unknown; they are not memory-safety refusals. Raw census logs remain at the path in config.json; [entries.csv](entries.csv) keeps the recorded first diagnostic and its raw reference. These are previously compiled objects retained before the minimal set was replaced, so this cohort measures their loadability against the final image, with that import limitation visible.

Conclusion: the final census establishes22 verified entry variants and66 explicit refusals, alongside69 infrastructure and11 incomplete outcomes. The requested206-slot table has22 verified,63 rejected,66 infrastructure,11 incomplete and44 unrecorded slots. The different old/new refusal totals do not establish detection of the fixed defects. No version was published or invoked.
