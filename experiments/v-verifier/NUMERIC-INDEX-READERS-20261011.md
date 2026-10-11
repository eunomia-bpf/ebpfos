# Numeric indices in scalar-reader profiles

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Accept numeric offsets into independently supplied objects in the existing use profile | Pending next containing WK full run; `vmstat_show` gains its missing source-argument tag and checked scalar read | 8,192 separate-native/eBPF KVM pairs, six words per case, zero differences; reader independently admitted |

WK's 113 unsized prototypes supply the source cohort. Only `vmstat_show` changes its scalar-read profile among 211 queried pointer formals. Its original emits 107 instructions; the candidate emits 112 plus the checked reader. Indexing establishes no bounds or pointer authority. Five positive and six negative host profiles pass, including rebuilt/null-base exclusions, extraction and changed-callee checks; the earlier forwarded reader remains covered.

The final representative admits four functions and processes 127 verifier instructions under the unchanged 1,000,000 limit. The initial missing-packet-ABI refusal and subsequent wrong-global-target attempt execute zero eBPF cases and remain raw. Nofault still awaits U's binding and its source/destination ABI; the PMU phase regression remains open. No original-body load or full-image run was launched.

Raw: `results/v-numeric-index-readers-20261011/raw.tar.gz`; [key CSV](NUMERIC-INDEX-READERS-20261011.csv). LLVM 18.1.3, separate canonical native image `b068d04e3e74` and frozen L1 image `2cb639d4f871`, reused in place. The frozen WK baseline and archived HEAD candidate retain their actual compiler inputs.
