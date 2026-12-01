# A missing launcher argument leaves CMake's previous launcher active

VERIFIED reported on 2026-11-16 at 10:02 UTC that a Workspace restart had
removed ccache while the shared toolchain cache still selected `/usr/bin/ccache`.
Every toolchain build stopped at its first C object until both cached launcher
entries were cleared. Omitting a `-D` argument does not clear CMake's cache.

The toolchain configure command now always supplies the current C and C++
launcher values, including empty values when ccache is unavailable. This
repairs mutable configurations without changing compiler flags or parallelism.
Historical immutable-source branches that skip configuration are unchanged.
On 2026-11-19 the current binary was absent and the two shared cache entries
were already empty; this fix prevents recurrence rather than reporting a new
blocked build. No cache file was edited by this repair's checks.

The existing host argument control checks absent/present/absent launcher
selection for inherited and explicit worker counts, intercepting all actual
configure/build processes. Queue1017 passes; the check establishes emitted
arguments, not a compiled result. Details and limits are in the
[cleanup report](../../../experiments/testclean/analysis.md#cmake-launcher-cache-recurrence-2026-11-19).
