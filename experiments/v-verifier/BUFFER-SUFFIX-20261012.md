# Checked buffer suffix instruction

Raw: `results/v-buffer-stos-20261012/`; [key CSV](BUFFER-SUFFIX-20261012.csv). Kernel `e9fd2250c` adds one REP STOSB consumer; verifier analyses and budgets remain unchanged.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Original base/count with a scalar instruction window; only proved unsigned suffixes select it | WK scoped hubs +0; full-run acceptance pending | 8,192/8,192 copy/suffix pairs match separate native Linux; 1,432 distinct results |

Four-vCPU KVM: **45 loads, 18 admissions / 27 expected refusals**; seven initialized windows execute and check the result and all 16 caller bytes. Three privileged uninitialized-stack admissions never execute; their direct-read baseline confirms stock CAP_PERFMON behavior. Caller extent, NULL, readonly and unchanged-size checks remain enforced. Windows check offset before subtraction, fence before address formation, preserve flags and return no pointer alias.

[WK’s scoped table](../../archive/history/wk-runs/wk-hubs-20261012T100549790333Z.md) records five emitted units and two existing dependency admissions: user copy still rejects suffix arithmetic; nofault rejects current-task field authority (type 45204, offset 2028, width 4). Its audit and analysis/CSV were published before a frozen/live retention API mismatch stopped cleanup; no KVM rerun is needed.

Host controls select three proved forms and exclude five unsupported forms, including a valid signed write before an interior base. Unknown callee results remain unmatched: `_copy_from_user` still needs a source count-result proof; nofault width/fault-store stages remain open. No copy-hub fault path, boot or whole-image admission is claimed.

The measured image is `b08eed32ca0aa060e493d988fca405cb66a1c320ebdf7f27a6d34f61ee82a236` at `.build/v-buffer-contract-20261012/image`, frozen base `0243138642ac` plus the five earlier contract files and the new consumer; canonical configuration delta is empty. The original canonical image boots separately as oracle. Compressed records retain failed annotation/build/plugin attempts, the corrected privilege expectation, exact sources, commands and actual hashes. Canonical assets remain in place.
