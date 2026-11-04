# Retired native read trial

The native pointer/storage consumer and its executable recipe were removed
on 2026-10-07 under the end-state design. The unchanged
[historical report](../../archive/history/toolchain-before-end-state/v-native-read-trials/BTF-PERCPU-STORAGE.md) records the earlier trial; its commands
are no longer supported and its native-route counts are not closure credit.

Current [type designs](../../docs/idioms/README.md) and
[closure evidence](STATUS.md) use compiled closures and a separate native oracle.
