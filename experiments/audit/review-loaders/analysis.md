# REVIEW-021 and REVIEW-027

## Question
Can the packager and both cold loaders share source-section decoding and an ordered union-view preference?

## Setup
The existing entry API header now decodes both `component/` and `component.s/` source sections. The native component packager, image loader and version loader use it. Native descriptor sections retain their separate format.

The existing BTF slots module now owns `rt_btf_prefer_method`: retain the first matching source prototype, otherwise the first available prototype. Both loaders use that preference. The image loader retains its early exit once a compatible view is found. Version loading retains its existing source-FD ownership.

The existing BTF helper test was extended with decoder and ordered-choice cases. Both complete loader sources passed clang syntax checks with the kernel UAPI and libbpf headers. The actual helper binary and packager ran in KVM on the retained IMAGE kernel with 2 GiB. The packaged IR retained both ordinary and sleepable sections.

## Results
| Check | Result |
| --- | --- |
| Focused BTF helper suite | Pass |
| Both production loader sources compile | Pass |
| Actual libbpf source/union choice in KVM | Pass |
| Both entry kinds packaged in KVM | Pass |

## Limits
The KVM control exercises the actual metadata helpers and packager. It does not claim a new live operations-table publication or verifier result. No ordinary call-path code changes. Initial syntax-check commands lacked the exported-header define; the corrected complete sources compiled.

## Conclusion
Source entry decoding and union-view preference each have one shared implementation used by every identified caller.
