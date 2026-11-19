# Case study 5 execution record

KOPS resumed this case on 2026-11-19 after the login limit. The kernel and
compiler remain frozen at repository a9fb3c7c94, kernel7538567c23. The older
register-class repair is suspended. The question and three guest arms remain
those of plan.md; this record does not change the case or its pass criteria.

The first step establishes whether the existing image and scope mechanism
can execute the claim. Evidence is retained under
/workspaces/store/trees/edit-loop-native/raw/case5-resume-20261119 and in
resume-20261119-evidence.json. This is source and artifact inspection,
not a guest experiment or a verification proof.

| Required fact | Observation | Outcome |
| --- | --- | --- |
| Frozen will image | Native image mtime is2026-11-18 11:58:42, AOT image mtime2026-11-13 19:14:15; both predate the freeze and the frozen source pin | Frozen-image boot pending |
| Selected scope executes verified functions only | image_link.c refuses failed replacement objects under verified_only and publishes surviving entries; kernel_rule.c:319 retains the original table when operations are absent | Complete-view enforcement unestablished |
| Exploit succeeds in the native positive control | Current overlayfs copy_up.c:1152 rejects unmapped uid/gid with EOVERFLOW | Historical positive control unestablished |
| Trusted service keeps native throughput | Requires the guest arms on a suitable image | Unmeasured |

The loader's verified-only publication is useful evidence for case study2.
For case study5 it describes the offered replacements, not every function a
container can reach. A missing publication is not evidence that the
corresponding original path was disabled. Likewise, memory-safety admission
alone does not prove that an ownership or permission error changed. The
planned CVE comparison needs its own positive control and execution evidence.

The static path shares in plan.md belong to the historical950 census and its
image. They are not frozen-pin measurements and are not promoted here to
a container isolation result. New verified definitions and throughput are
unmeasured; no guest boot was attempted on the old retained images.

The next execution dependency is the frozen image on will, with its build
owner's actual receipt. Case5 also needs evidence for all reached functions,
including paths left at the original implementation; merely offering the
verified subset does not establish that claim. These limitations have been
sent through coordination.md for the frozen-run owner. Kernel, verifier,
compiler, benchmark settings and design remain unchanged. No private image
or source copy was created, and all raw data is retained.
