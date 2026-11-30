# Append-fd release-probe control, job 2503

Question: does avoiding Python append-mode SEEK_END resolve the tracefs failure?

Setup: unchanged frozen Native image, existing nginx/Redis 30-second application control with four CPUs and 2 GiB, no replacement package or compilation. Same targets and trace buffers as2502; only the diagnostic file write changed. Full guest archive, serial, receipt and application records are retained here.

| Observation | Result |
|---|---:|
| Application control | pass |
| Location-only probes enabled | 5 / 5 |
| Register-fetch probes enabled | 5 / 5 |
| Probe errors | 0 |
| Frozen CC / LD / AR | 0 / 0 / 0 |

Every direct append-fd write completed with the expected byte count and each event was enabled. FileIO append-mode open performs SEEK_END, which tracefs seq_lseek rejects; direct os.open(O_WRONLY|O_APPEND)/os.write avoids this userspace seek. This identifies and fixes the diagnostic tool failure, without changing the kernel, image, trace targets or application settings. The control does not load the upstream component, so it makes no callback-reclamation conclusion. Native2472 remains unresolved. Next use this now-qualified observer with the immutable Native2470 package.
