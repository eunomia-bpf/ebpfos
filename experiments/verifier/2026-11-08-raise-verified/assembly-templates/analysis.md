# Native-sequence source templates and MC opcodes

Trusted definitions with retained native-sequence markers: 11275. Source forms describe their own inline assembly; a form is not a proof that it causes the marker or the final rejection. One definition can appear in several template rows. The combined signatures count every definition exactly once, including missing source forms and incomplete MC decoding. KOperation proofs remain pending.

Full templates, constraints, opcodes, memberships and signatures are in the paginated CSV tables beside this report.

| Template | Definitions | Source sites | MC opcodes | Status |
|---|---:|---:|---|---|
| template-00005 | 3983 | 9501 | [] | decoded |
| template-00274 | 2812 | 3257 | ["MOV64rm"] | decoded |
| template-00116 | 2469 | 3895 | ["TRAP"] | decoded |
| template-00190 | 2266 | 2740 | ["INC32m"] | decoded |
| template-00177 | 2197 | 2923 | ["DEC32m"] | decoded |
| template-00162 | 1390 | 2109 | ["CALL64pcrel32"] | decoded |
| template-00004 | 1311 | 2195 | [] | decoded |
| template-00201 | 1311 | 2196 | ["LEA64r"] | decoded |
| template-00090 | 1265 | 2748 | ["CMPXCHG64rm"] | decoded |
| template-00262 | 1155 | 1378 | ["MOV32rm"] | decoded |
| template-00273 | 1051 | 1737 | ["MOV64rm"] | decoded |
| template-00111 | 831 | 1110 | ["XADD32rm"] | decoded |
| template-00161 | 817 | 824 | ["CALL64pcrel32"] | decoded |
| template-00115 | 813 | 1267 | ["TRAP"] | decoded |
| template-00191 | 807 | 1587 | ["INC64m"] | decoded |
| template-00028 | 805 | 926 | ["BT64mr"] | decoded |
| template-00098 | 386 | 865 | ["OR8mi"] | decoded |
| template-00059 | 352 | 397 | ["PUSHF64", "POP64r"] | decoded |
| template-00324 | 322 | 514 | ["TZCNT64rr"] | decoded |
| template-00081 | 312 | 506 | ["AND8mi"] | decoded |
| template-00164 | 312 | 352 | ["CLI"] | decoded |
| template-00318 | 312 | 445 | ["STI"] | decoded |
| template-00095 | 310 | 412 | ["INC32m"] | decoded |
| template-00088 | 298 | 373 | ["CMPXCHG32rm"] | decoded |
| template-00224 | 254 | 354 | ["MOV64ri"] | decoded |
| template-00042 | 240 | 421 | ["CLAC"] | decoded |
| template-00043 | 240 | 397 | ["STAC"] | decoded |
| template-00092 | 238 | 336 | ["DEC32m"] | decoded |
| template-00208 | 222 | 353 | ["ADD32mi8"] | decoded |
| template-00176 | 210 | 308 | ["DEC32m"] | decoded |

Source inventory: `/workspaces/store/trees/edit-loop-native/raw/verified-assembly-20261112T131659Z/inline-mc.json`.
Marker cohort: `/workspaces/store/trees/edit-loop-native/raw/verified-census-20261112T090427Z/entries.csv`.
