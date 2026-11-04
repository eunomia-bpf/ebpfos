# Build support

- `build-kernel-image.sh`: the existing kernel-image build entry point.
- `build-busybox-kernel.sh`: the existing BusyBox-capable kernel build entry point.
- `build-pahole-globals.sh`, `pahole-globals.sh`: prepare and invoke the pahole path used for global type metadata.

The root [Makefile](../Makefile) and [testing documentation](../docs/testing.md) describe their callers.
