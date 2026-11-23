# Wine64 on the frozen isolation image

Question: can a selected unprivileged Wine process use the relaxed low-address policy while its peer keeps the machine policy?

Setup: c6426300d8 Native/AOT, unchanged 2 GiB/four-vCPU guests. The extra read-only data disk holds prebuilt Wine64 and its installed dependency closure. Each of two UID-65534 workers imports and queries 1,024 patterned registry values in a private overlay of one initialized Wine prefix. A separate ctypes mmap probe requests page zero. Eight independent jobs cover machine-off, machine-on, process-tree and cgroup arms on each image; config.json lists their IDs. Reader 2172 uses the retained outputs.

| Policy, on each image | Selected maps zero | Peer maps zero | Matched registry values |
|---|---:|---:|---:|
| Machine minimum enabled | 0 | 0 | 2,048 |
| Machine minimum relaxed | 1 | 1 | 2,048 |
| Selected process tree relaxed | 1 | 0 | 2,048 |
| Selected cgroup relaxed | 1 | 0 | 2,048 |

All 16 workers complete import and query with return code zero; all 16,384 values match. Four scoped receipts each record one trusted program, zero verified programs, one publication and one restoration. results.csv retains every timing and mmap result, and host.csv/memory.csv retain shared-host context. Wine64 succeeds in both minimum settings: its registry workload does not need a zero mapping. This is a real Wine64 application plus an independent policy probe, not a demonstration of compatibility for a legacy 16-bit program. These single windows do not establish a causal Wine throughput effect.

Earlier attempts retain dependency, HOME ownership, missing generated zlib1.dll and full-/tmp failures. The package's existing post-install action supplies the DLL bytes in the data filesystem; neither Wine nor the image is compiled. Two complete prefixes filled the original tmpfs, so the completed arms use two private overlays of a single initialized seed with unchanged guest memory. Native process-tree job 2151 represents a successful mmap at address zero as ctypes None, errno zero: the reader preserves that original field and normalizes it to numeric zero. Later workers record zero directly.

Conclusion: real Wine64 state remains correct under all four policies; the independent probe confirms selected-only relaxation on both images. Legacy-program compatibility and the debugging error-capture result remain separate measurements.
