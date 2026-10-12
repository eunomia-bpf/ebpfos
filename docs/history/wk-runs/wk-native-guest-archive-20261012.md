# Queued guest uses its matching libbpf archive

Raw: `results/wk-native-guest-archive-20261012/`. [CSV extract](wk-native-guest-archive-20261012.csv).

SC's candidate `.build/sc-native-set/image` has unchanged canonical configuration and bzImage SHA256 `122c6444e8aa770b6e12bcd1d1b902f488b370d8714afdecc0037c3efe8da194`. Its matching libbpf is `image/tools/bpf/resolve_btfids/libbpf/libbpf.a`, SHA256 `7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`. WK's usual sibling `source/tools/lib/bpf/libbpf.a` does not exist for this build. This is an observed preparation-path mismatch, not a compiler or verifier rejection; no loader failure or KVM run is invented.

`kernel_transition.refresh` now accepts a queued `libbpf_archive` alongside `kernel_build` and `native_set`. It selects that archive through the existing `EBPFOS_LIBBPF_ARCHIVE` interface before replacing the sole controller process, so the native list and descriptor image arrive with their matching loader library. A missing explicitly requested archive leaves the request and prior override intact. The existing completed-audit boundary, configuration check, worker counts and verifier limits remain unchanged.

Ten host controls pass. They cover combined native/image/archive selection, replacing a previous guest's override, missing-archive preservation, complete-audit/configuration requirements, preserved workers and stock/L1 boundaries. Raw retains the exact tested small sources, control output and artifact readback; images, BTF and archives were read in place.

This step does not queue the candidate before SC's compiler, kernel pin and scoped evidence are pushed. The current full wave continues on image `9534c876d19e`; its admission and closure remain pending. No native-set admission or BusyBox gain is claimed. After this analysis and CSV are pushed, unused host diagnostics retire.
