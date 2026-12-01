# A sleeping module-parameter observer held the controller's mutex

The [owned-epoch KVM run and CSVs](../../experiments/v-linking/owned-epoch-20261028/analysis.md)
retain a passing preliminary native oracle and an incomplete migration guest.
Its controller prefix was not exported before timeout, so it supplies no
migration assertion credit or recovered guest stack.

Source inspection found a fixture lock cycle. Linux
[param_attr_show](../../kernel/kernel/params.c:561) holds the module's parameter
mutex while invoking a getter. The observer getter called an old version that
slept until the controller changed `hold`. Reading `ready` or writing `hold`
through another parameter of the same module needs that same mutex. The
controller could therefore block before releasing the sleeping observer.
This explains a fixture failure path; the source argument is not a guest
stack observation.

The corrected diagnostic observes the version through procfs and keeps the
short control parameters separate from the sleeping call. The final pair
passes 16 native and 135 migration checks, including old-frame refusal and
return, with complete output and module unload. The first transcript, image
and exact fixture inputs remain in `results/v-owned-epoch-20261028/kvm01/`
and `/workspaces/v-inputs/owned-epoch-20261028/attempts/`.

The opaque-lifetime epoch fixture repeats this with a parameter **setter**.
Its removal callback sleeps while the same module mutex protects `ready` and
`hold`; the V guest was interrupted without assertion or stack credit.
`results/v-l5-lifetime/guest-sysfs-lock/` records that attempt. Invoking the
absent-ID removal through a procfs diagnostic avoids the parameter mutex while
keeping the real old removal frame available to the journal's stack check.
The [workstream CSV](../experiments/v-linking/l5/results.csv) records the final
Native/verified pair separately; this does not prove general concurrent free.

Before making a test callback sleep, inspect the locks held by its caller and
by every progress/release control. A module-parameter getter is not an
unlocked observation endpoint. No Linux function or ordinary call-path check
was changed to repair this test. Evidence and scope rules remain in
[CONTRIBUTING.md](../../CONTRIBUTING.md).
