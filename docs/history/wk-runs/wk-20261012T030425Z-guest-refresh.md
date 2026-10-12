# Descriptor refresh after the completed full run

Raw: `results/wk-20261012T030425Z/guest-refresh/`. [CSV extract](wk-20261012T030425Z-guest-refresh.csv).

The published fixture-free L1 request arrived after the `235356Z` completed boundary. WK stopped the intervening `030425Z` attempt with SIGINT while it was preparing source bindings, before per-function compilation or KVM; its raw preparation and explicit superseded state remain. The existing refresh helper consumed the real completed `235356Z` audit and checked unchanged configuration before selecting P’s published image.

The first restart stopped before creating a run: the moved image lacked the assumed sibling `source/tools/lib/bpf/libbpf.a`. Its failure log remains compressed. The known L1 archive from `.build/u-cpu-image-172/source/` supplies the existing pre-load field-access API; seven checked libbpf source/header files match the current pin exactly, and the new kernel commit changes no libbpf files. Linking that archive at the missing companion path repairs setup without copying IR, BTF or images. The loader recipe continues hashing the actual linked archive.

The sole full reader, PID 1592685, starts `results/wk-20261012T032234Z/` on fixture-free image SHA256 `2038aa1b6991d03d5d5d8f901e7a4fa3d714cebcac92de40d6d705cef5ab9f8f`, with the same configuration and limits. Its startup analysis/CSV is published independently. This refresh is preparation evidence, not a new KVM verdict, closure gain or complete rerun time. The bootstrap, consumed request, old-process stop observation, initial failure, new identity and small CSV remain compressed. Raw payloads are retained.
