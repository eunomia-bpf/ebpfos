# Complete AOT ext4 within-boot segments, job 2471

Question: what changes when the same running applications alternate between the image ext4 and the different upstream ext4 implementation?

Frozen kernel c6426300d8, AOT image, immutable runtime package retained by 2395. One 2-GiB, four-vCPU guest pinned to host CPUs 0–3; eleven planned 30-second segments alternate image/upstream, with ten policy updates. Continuous HTTP, Redis SET/GET with AOF, PostgreSQL (16 clients, four workers, seed 42), and repeated libbpf builds execute throughout. Application build/database data use the existing installed-userland ext4 disk in a QEMU write snapshot. No kernel, Native, AOT, loader, verifier, JIT or application binary was rebuilt. The application compilation workload itself runs make -j4 as planned.

| Observation | Result |
|---|---:|
| Complete segments / successful policy updates | 11 / 10 |
| Loaded trusted programs / normally verified programs | 842 / 0 |
| Entries published and restored / operation maps published and restored | 800 / 36 |
| Transaction, publication, restoration, pipeline errors | 0 |
| Redis keys checked / mismatches / application connection errors | 8,000 / 0 / 0 |
| Build attempts / valid ELF / successful validations | 18 / 18 / 18 |
| Loader, build loop, pgbench, pg_amcheck status | all 0 |
| Pg transaction log files / parser errors | 4 / 0 |
| Policy update syscall wall time, median / maximum | 0.044866 / 0.059486 ms |

Median adjacent upstream/image ratios (all ten adjacent pairs retained):

| Application | Throughput | p99 latency |
|---|---:|---:|
| HTTP selected | 0.955663 | 0.987744 |
| HTTP peer | 0.994444 | 0.984866 |
| Redis SET | 1.023084 | 0.948798 |
| Redis GET | 1.024098 | 0.940074 |
| PostgreSQL | 0.967539 | 1.036241 |

`adjacent-summary.csv` gives every metric's median and full min/max; segment CSVs retain every observation and host load/run-queue wait. Build duration median ratio is 1.033839; build-start count ratios are coarse counts, with builds crossing switches, and do not establish an isolated compiler throughput gain. Pg results now come from four retained timestamped transaction logs, not the overall 690-second client summary. The Pg client continued beyond the timed segments; that additional exposure is not included in segment throughput.

Host-observed segments span 29.611–30.418 seconds. Host load1 reached 15.38; aggregate wait across four vCPUs was 69.293–72.271 seconds per segment. Native 2472 ran concurrently on the same host CPU pool. Adjacent pairs share segments and are not independent replicates. UART notification boundaries have scheduling uncertainty. These are observed workload differences under contention, not an isolated implementation-speed claim. The update syscall duration is not an all-CPU pause.

The full guest archive and serial log retain before/live/rollback captures; the separate capture index records 22/3,025/1,223 reads, with 3/2/578 nonzero return codes respectively. Many rollback readers race disappearing processes/FDs. Sweeps are not atomic snapshots and do not prove complete callback references, coherent prepare/commit state, or safe code reclamation. The 42 entries without resident bindings retain the existing whole-call-surface limitation. AOT success does not close the independent Native 2472 asynchronous callback failure.

Reader 2480 exported this existing run without a new guest; all requested attachments were present. Frozen-image build invocation count is zero (direct runners); host export worker CC/LD/AR is 0/0/0.
