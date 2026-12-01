# Apache and Unbound verified fast-path examples, 2026-12-01

Question: do the two new examples run on the frozen bundle kernel, load both programs at the verified tier and restore them?

Setup: bundle examples-bundle-20261201 (Native kernel c6426300d8, four vCPUs, 2048 MiB). No image, kernel or bundle member changed. The bundle rootfs carries neither Apache, wrk, Unbound nor DNSperf; each example's `stage.sh` downloads the Ubuntu packages (Apache 2.4.58, Unbound 1.19.2, DNSperf 2.14.0) and builds wrk 4.2.0 into `payload/`. The component is the producer's verified package from verifyfast (accounts apache and unbound, commits 4451e91445 and 559b610a91), loaded by the guest's image-link with `--load-verified-tiers`. Host dry run: `sh -n` on all scripts, the 7 documented-command checks (`test_examples.py -k documented`), `-V` on each staged server and an unresolved-library check.

| Example | Job | Native | Native + component | Ratio | Verified/trusted | Linked/restored |
|---|---:|---:|---:|---:|---|---|
| apache-fastpath | 3295 | 18538.73 req/s, p99 7.75 ms | 249368.77 req/s, p99 0.163 ms | 13.45 | 2/0 | 2/2 |
| unbound-fastpath | 3297 | 7795.79 q/s | 4665.06 q/s | 0.60 | 2/0 | 2/2 |

Apache: 7,506,114 fast-path hits for 7,506,084 requests; replies identical (4302 bytes); no wrk errors. Unbound: all 139,960 queries on the fast path, 0 lost, NOERROR 100%, replies identical (50 bytes). Host one-minute load at submission: 12.15 (Apache), 8.32 (Unbound); other jobs shared the host.

Unbound did not reproduce cohort 3248's 11.58x. Mean latency fell from 0.116 to 0.040 ms, but DNSperf's rate stayed at thousands of queries/s in both windows, so the client paced throughput; the cohort's Native baseline (764.62 q/s) was also ten times below this run's. The single pair is reported as measured; no rerun and no tuning.

Job 3295's test exited 1 after the guest finished: the test read `result.json.gz` under the relative `--guest-results` path, while the vm output went below the case folder. The guest command exited 0 and printed the result; its output was copied to results/cli-fastpath-apache-20261201. Job 3297 used an absolute path and passed. The Apache example was not rerun.

Each run is one Native/component pair and does not establish a repeatable performance factor. Raw output stays under results/cli-fastpath-apache-20261201 and results/cli-fastpath-unbound-20261201 (untracked).
