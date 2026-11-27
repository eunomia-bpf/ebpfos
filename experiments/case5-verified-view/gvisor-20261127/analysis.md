# Case 5: the untrusted container under gVisor (RQ7)

Coordinator, 2026-11-27. The case 5 comparison row: the same untrusted nginx container, the same trusted peers (nginx and PostgreSQL), rootfs, service-data disk, guest size (4 GiB, 4 vCPUs) and commands as the native-out arm (1618) and the verified-view arm (1622), with the container run under gVisor instead.

## Relation to the 11-24 comparison

The gVisor and VM comparison of case 5 already exists: `../gvisor-vm-20261124/analysis.md` (VERIFY, 11-24) ran six gVisor arms (1540-1589, runsc 20261123.0), six VM arms booting the stock Ubuntu 7.1.8 kernel as a separate guest (`vm-stock`, 1545-1588) and six Native controls under one runner at 2 GiB, without the case 5 programs. This run adds what that runner left out: the case 5 programs executed inside the gVisor sandbox, and the 4 GiB guest of 1622, so the gVisor container sits beside the verified-view arm under the same settings. The VM arm is the 11-24 `vm-stock` series; a VM nested inside this guest is unavailable (VIRTUALIZATION off) and is not needed for it.

## Inputs

- gVisor runsc 20261123.1 from gVisor's official apt repository (https://storage.googleapis.com/gvisor/releases, dists/release), .deb SHA256 matching its Packages index (fa4ab166...). Staged at `/workspaces/store/gvisor-runsc-20261127/` with `README.md` and `SHA256SUMS`. Nothing compiled.
- Guest kernel: the frozen Native image (`inputs/native.bzImage`); its config has SECCOMP_FILTER=y and USER_NS=y, so runsc runs on the systrap platform.
- Arm: `view.py --arm native-gvisor` (07de29310d, c2f7ce1cf0, 34cd78f548, b43a02d1d6). The server runs through `runsc --network=host --ignore-cgroups --overlay2=none run` with a bundle that keeps the guest network namespace, the guest root and `/service-data`, and every capability the native server process has. Each case 5 program runs through `runsc do -force-overlay=false`.

## Runs

| Job | Run | Result | Named defect, fixed before the next run |
|---|---|---|---|
| 2005 | 20261127-will-case5-gvisor-01 | failed | runsc's sidecars (`/usr/bin/gvisor-bin/gvisor_sentry` and six more) were not staged in the guest |
| 2006 | 20261127-will-case5-gvisor-02 | failed | `runsc do` puts the sandbox in a new network namespace without the guest loopback: nginx `bind() to 127.0.0.1:8080 failed (99)` |
| 2007 | 20261127-will-case5-gvisor-03 | failed | the default self-backed root overlay could not create its file store under the guest root |
| 2008 | 20261127-will-case5-gvisor-04 | complete | — |

Each rerun is the one run allowed for its named defect. Raw output of every run is kept under `raw/usecase-applications/<run>/`.

## Services (one run per arm, absolute values)

| Arm | Untrusted nginx req/s | mean / p50 / p99 latency | Trusted peer nginx req/s | PostgreSQL TPS (latency avg) | Integrity |
|---|---|---|---|---|---|
| Native, outside any view (1618) | 8,778.70 | 3.92 / 3.71 / 12.53 ms | 9,525.65 | 657.03 (24.35 ms) | 0 / 0 / 0, pg failed tx 0 |
| AOT, verified view (1622) | 5,932.42 | 6.62 / 5.32 / 54.11 ms | 7,164.05 | 507.28 (31.54 ms) | 0 / 0 / 0, pg failed tx 0 |
| Native, container under gVisor (2008) | 637.83 | 50.10 / 49.87 / 76.72 ms | 18,021.86 | 755.28 (21.18 ms) | 0 / 0 / 0, pg failed tx 0 |

- The untrusted container serves 0.073 of its native request rate under gVisor and 0.676 inside the verified view; the verified view serves 9.30 times the gVisor rate.
- The trusted peers run faster beside the gVisor container (18,021.86 req/s, 755.28 TPS), because the container itself consumes far fewer requests in the same window; they are reported as observed, not as a gain.
- Host load differs between the runs (1618 ran on a busy shared host, procs_running 9–10; 2008 near idle, 1), and the verified-view arm runs on the AOT image, so its ratio includes the AOT cost. Each arm ran once; no ratio here is a paired estimate.

## Case 5 programs inside the container

Return codes, native (1618) against gVisor (2008); the last output line under gVisor is in `programs-2008.csv`.

- Same result: dev_in_maps 0/0, splice_read 0/0 (both print the retained lower bytes), test_mremap_vdso 0/0, gup_longterm 0/0 (24 skips), mremap_dontunmap 0/0, mrelease_test 0/0, mlock-random-test 1/1, cow 1/1, file_stressor 143/143 (both reach the 40 s timeout), set_layers_via_fds 1/1.
- Different under gVisor: mseal_test 0 → 4 ("sealing not supported"), map_populate 0 → 1 (2 failures), madv_populate 1 → 4 (skip).
- Run only in 2008: map_fixed_noreplace 0 (9 pass), mremap_test 0 (18 pass, 5 fail, 3 xfail), mdwe_test 1, mkdirty 1, pagemap_ioctl 4 ("Failed to initialize userfaultfd").

The verified view (1622) gave the native result on all 13 programs it shares with 1618 (`../reproducers-will-20261124/inside-outside-1622.csv`).
