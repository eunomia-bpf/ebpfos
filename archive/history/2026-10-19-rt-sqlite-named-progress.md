# RT shared SQLite pipeline progress replacement

Prior live rows retained when reporting 3988abc98 and framework 76b166978.

From docs/implementation.md:

| RT | assistant (assistant model) | Useful per-process components remain primary; fixed COW/hash case is closed negative. Shared session ownership is repaired; P entry refusals remain secondary. | **Landed `ffbf7384f`, 2026-10-19:** task collection/replay scopes roots by (session, PID). The old reader accepted 48 relabelled root calls; the fixed reader refuses. Two cooperative KVM sessions run four worker groups: 128 complete jobs, 56 compiled entries, two native output and four job-table differentials, full journal restoration; 37 host controls pass. One existing entry, new names 0; no per-call price or new usefulness credit. Fixed mixed 344.652–357.652 ms still loses to uniform 330.687 ms. Independent compiled mutable writers, useful conflicting policies and VMA routing remain open. [Evidence/CSVs](../experiments/rt-live/session-ownership-20261019-01-analysis.md). |

From docs/acceptance-pocs.md:

| 6 | Per-process shared-state compatibility | RT | Unaccepted; independent cooperative-session checks pass. Fixed COW/hash usefulness case remains closed negative. | `ffbf7384f`: repair cross-session execution credit; old reader accepted 48 relabelled root calls. Separate native/compiled KVM supports two sessions/four worker groups, 128 jobs and 56 compiled entries; 37 host controls pass, all journals restore. Native helper-mediated memory policies remain two existing verified versions, not independent compiled allocator algorithms. New names 0; per-call price unmeasured. [Current evidence](../experiments/rt-live/session-ownership-20261019-01-analysis.md); [negative usefulness case](../experiments/rt-live/cow-policy-20261019-01-analysis.md); [credential evidence](../experiments/rt-live/credentials-20261019-01-analysis.md). | `ffbf7384f`; prior 7d0042254/f25adabf9; full usefulness/mutable-writer acceptance open |
