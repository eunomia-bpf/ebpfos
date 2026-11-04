# Select the native guest's actual library in a fresh rerun

Raw: `results/wk-native-rerun-library-20261012/`. [CSV extract](wk-native-rerun-library-20261012.csv).

The active full controller received the matching archive through the queued
refresh environment, and the scoped controller has its own historical-runner
fallback. A fresh full CLI invocation still selected the absent sibling
`source/tools/lib/bpf/libbpf.a`. The generated native rerun command retains the
correct image and frozen list but does not inherit the earlier process's
environment. This repeats the [observed scoped failure](wk-hub-native-context-20261012.md).

The full runner now uses the existing image's
`tools/bpf/resolve_btfids/libbpf/libbpf.a` when that default sibling archive is
absent. Existing source-layout selection and explicit overrides are preserved;
an explicit missing override remains missing. Stock library selection is
unchanged. Actual archive bytes are still inputs to existing build/cache
recipes; no archive, IR, BTF or image is copied.

Eighteen host controls pass: four library-layout cases, two native command
controls and twelve completed-boundary transition controls. With no inherited
environment, the actual active image/list configure successfully and select
library `7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`,
matching the earlier verified handoff. The old sibling path is absent.

STATUS's rerun command now selects the active eleven-import guest and frozen
list. Its purpose is an incremental rerun using current compiler sources; it
does not recreate the completed earlier compiler snapshot. The active frozen
process continues, and the thirteen-import guest remains queued after its full
audit. This host selection check starts no compiler or KVM experiment and
claims no admission, closure or BusyBox improvement.

Compressed tested source and readback/controls remain until this analysis and
CSV are pushed, then unused diagnostic raw may retire. Consumed guest and cache
inputs remain in place.
