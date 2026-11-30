# Retained census1502 and census1802 comparison

This report reconciles two normal-load observations by exact function name. Corpus membership,completed refusals and incomplete/budget outcomes remain separate.

Job1878/trial1795275306775911232 returns0. The recorded verified share changes22,061/31,750(69.4835%)to20,980/31,692(66.1997%):-1,081verified entries and-3.2838percentage points. Different kernels,corpora and incomplete outcomes mean this is not1,081newly rejected definitions. The reader also finds267object-name reuses for different functions,so object ordinal is not the join identity.

Reproduce the existing host comparison with the retained inputs:

```sh
python3 experiments/verified-share-1502-1802/compare.py --out results/census1502-1802-example
```

The default inputs are `/workspaces/store/trees/edit-loop-native/raw/verified-census-20261118T211847Z` and `/workspaces/store/trees/edit-loop-native/raw/verified-census-04-isolation-20261120T215758Z`,plus the recorded source tables and Git history. The command starts no guest and changes no verifier. [analysis.md](analysis.md),[summary.json](summary.json),[status transitions](status-transitions.csv) and [changed definitions](changed-definitions.csv) retain all outcomes and exact-name scope. Raw inputs must be retrieved from their original producing system when absent locally.
