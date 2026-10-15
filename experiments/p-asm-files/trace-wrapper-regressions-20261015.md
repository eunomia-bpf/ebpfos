# Trace-wrapper regression readback

| Rule checked | Advanced / admitted / lost | Differential test |
|---|---|---|
| U's committed c5c9e9a9b nominal-input repair on every38 P/V wrapper regression | 0 /0 /0; all38 remain unchecked | 76 paired KVM loads;76 unchanged original-body comparisons; no execution |

The current diagnostic driver supplies NULL under each existing nullable
contract. Both arms still reject: the matching common image has **two**
`bpf_raw_tp_link` candidates. Their first complete-graph difference is
`link.ops.update_prog.arg1.expected_attach_type` (enum shape). Stock lookup
requires one name/kind candidate before checking the body. No caller cast,
contract erasure, BTF normalization or verifier change is justified.

The already-built RT coherent image has **one** candidate. The common-image
rebuild must use the existing saved-header dependency closure:320 original
objects, including43 retained-export owners whose generated native interfaces
must be regenerated with their owning unit. Do not replace those units with
plain objects and silently discard the164-provider boundary. This is a
readback, not a rebuilt common image or a new native-registration claim.

[Verdicts](trace-wrapper-regressions-20261015-verdicts.csv),
[counts](trace-wrapper-regressions-20261015-counts.csv),
[images](trace-wrapper-regressions-20261015-images.csv),
[rebuild scope](trace-wrapper-regressions-20261015-rebuild.csv). Same
Linux7.1.8#6 image9e5b95be82c8, loader, authority and4 CPUs/4GiB for both arms.
The old-gate driver reverses only the six-line c5 change on the frozen source
snapshot; it is not claimed to be the historical WK binary. No full/module
batch or per-call timing. Raw: `results/p-trace-wrapper-regressions-20261015/`.
