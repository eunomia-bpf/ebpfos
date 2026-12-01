# Apache scoped receive fast path beside nginx

The existing HTTP receive component also benefits Apache on the frozen image. Across five alternating control/candidate pairs, Apache's median paired throughput increase is 622.1143% (7.221143 times control), or 85,848.41 req/s. Its median paired p99 difference is -6.76 ms. The nginx neighbour retains its original kernel policy and improves by a median 97.7139%, with p99 difference -4.62 ms. All ten arms completed once, without replacements or exclusions.

This answers RQ7/RQ3 for a third real service, a fixed immutable HTTP request, and the recorded normal lifecycle. It does not establish a general HTTP accelerator or isolate the cause of every part of the measured speedup.

## Setup and command

Same frozen Native kernel c6426300d8, 4-vCPU/2048-MiB KVM guests pinned to host CPUs 0-3. The exact retained nginx package raw/nginx-http-component-20261128/package is reused: inet_accept and tcp_close roots, two trusted programs, zero verified. No image, kernel, toolchain or component compilation. Apache master/workers run in /apache; nginx at port 8081 stays in root cgroup. Each receives concurrent wrk 4.2.0 traffic with four threads, 32 connections and 30-second measurement. Apache has a five-second warmup; the neighbour is unprewarmed in both arms. The unchanged component handles the 40-byte GET on port 8080, using Apache's actual captured response, an immutable 4096-byte object and dynamic Date.

Apache event MPM comes from Ubuntu apache2-bin 2.4.58-1ubuntu8.20, APR 1.7.2-3.1ubuntu0.1 and APR-util 1.6.3-1.1ubuntu7.1. Job 2927 staged 1539 kB of official packages into the one application base without installing a service. Plan review identified mod_dir/DirectoryIndex and DefaultRuntimeDir; these were supplied before the first guest. Host shell/dependency dry runs passed before guest jobs. The runtime repair later supplied UID/GID 65534 account records and libgcc_s.so.1.

Command: python3 tools/eval/workloads/nginx.py --tree /workspaces/store/trees/edit-loop-native --package /workspaces/store/trees/edit-loop-native/raw/nginx-http-component-20261128/package --out /workspaces/store/trees/edit-loop-native/raw/apache-http-20261130/cohort --server apache --cohort

## All pairs

Apache

|Pair|Control req/s|Candidate req/s|Change %|Control p99 ms|Candidate p99 ms|Change ms|
|---|---:|---:|---:|---:|---:|---:|
|0|8461.94|99101.37|1071.1424|50.47|2.85|-47.62|
|1|13562.92|97071.03|615.7089|8.71|2.57|-6.14|
|2|13799.46|99647.87|622.1143|9.27|3.08|-6.19|
|3|14158.94|95879.72|577.1674|9.11|2.35|-6.76|
|4|10851.66|96899.32|792.9447|17.88|2.28|-15.60|

Original-policy nginx neighbour

|Pair|Control req/s|Candidate req/s|Change %|Control p99 ms|Candidate p99 ms|Change ms|
|---|---:|---:|---:|---:|---:|---:|
|0|9860.68|23723.41|140.5859|47.94|4.84|-43.10|
|1|11941.39|23049.70|93.0236|9.35|4.74|-4.61|
|2|12155.98|24034.06|97.7139|9.68|5.06|-4.62|
|3|11099.02|22869.68|106.0513|10.35|4.89|-5.46|
|4|16761.05|22828.63|36.2005|6.91|4.99|-1.92|

These are medians of paired differences and percentages, not ratios of pooled medians. The neighbour throughput difference is +11,770.66 req/s. Apache p99 percentage difference has median -74.2042%; neighbour p99 percentage difference has median -49.3048%. Shared-resource relief is consistent with neighbour improvement, but this is not an independently isolated causal result.

## Execution, integrity and measurement boundaries

All five candidate loads report two trusted programs, zero verified, publication/restoration 2/2 and all related errors/return codes 0. All ten arms have zero file-integrity mismatches; all twenty before/after actual-server response comparisons match exactly at 4302 bytes. Normal shutdown returns 0, ending with zero Apache processes and zero socket records. Both services' raw wrk logs have no socket or non-2xx/3xx error lines. Apache logs contain normal notices; kernel logs contain no WARNING/BUG/Oops/panic fault headers. Candidate stderr retains existing libbpf section and legacy-stack diagnostics; it is not empty. Trusted execution is not a verifier proof.

Candidate clients completed 14,699,748 requests; the kernel queued 14,699,889 replies, 141 more (23-32 per arm). Queue and completion counters have different stopping boundaries, including final unread replies. Their ratio is an approximate engagement observation, not an exact completed-request fast-path fraction. No ratio clamp or counter-driven repeat was used.

Finite preflight 2935 returned 0: two actual fast GETs, 8604 response bytes, seven fallback forms plus fragmented input matching Apache, zero integrity mismatches, two trusted programs published/restored 2/2, normal shutdown 0 and zero remaining process/socket records. Its sched_wakeup filter selected seven process leader IDs from cgroup.procs. Zero matching wakeups covers those leader IDs only; event MPM worker TIDs were not fully covered. It does not establish zero worker-thread wakeups or any timed-cohort wakeup result. Its native warmup completed 68,029 requests in 5.10 s, 13,340.72 req/s, p99 13.92 ms; these are setup observations.

Per-arm maximum host load1 ranges from 4.96 to 10.05. Summed four-vCPU runqueue wait ranges from 15.244 to 36,550.160 ms. Pair0 control has 36,550.160 ms versus candidate 15.244 ms. Other controls have 35.887-106.391 ms; other candidates have 16.768-22.040 ms. Every arm remains reported. Shared-host variation prevents attributing the complete measured speedup or neighbour gain to isolation alone, or claiming a stable cross-host factor. Guest CPU counters are absent (null), although host observations are retained.

The measured scope is one fixed 40-byte GET, one immutable 4096-byte object, this Apache version and its recorded event-MPM/keepalive settings. It does not establish mutable-file invalidation, arbitrary HTTP/TLS/HTTP2, persistent installation or arbitrary-kill callback safety.

## Earlier failed preflights and review

2929 returned 1 on template-oracle ConnectionReset104. Its prepublication native warmup completed one request in 5.01 s: 0.20 req/s, 39 read errors and one timeout. The empty zero-latency distribution is not a latency result. It loaded two trusted roots, published/restored 2/2 with zero publication/restoration errors, and shut down with zero socket records.

2931 ran the native server without a component and returned 1: zero requests in 5.01 s, 81 read errors, zero timeouts. Its captured Apache log contains 31 UID65534 lookup failures, 31 child abort notices and 31 missing-libgcc_s unwind messages. Normal shutdown returned 0 with zero sockets. Repair df91405087 supplied the guest account records and unwind library; these errors did not recur in 2935 or the timed cohort. Both original failures and all their raw logs remain preserved.

A fresh independent reviewer recomputed all twenty Apache/neighbour wrk logs and confirmed every RPS/p99 and paired statistic. Input size/mtime records agree for the frozen image, Apache, wrk and candidate objects; actual 4-vCPU/2048-MiB KVM pinning and cgroups were confirmed. The review supports this fixed-request third-service result as additional RQ evidence, subject to the counter, wakeup, host-variation and lifecycle boundaries above. No repeat was requested or run.

Raw evidence is reachable through untracked results/apache-http-20261130, a link to the one persistent tree raw/apache-http-20261130, including earlier failures and cohort. Queue 2937/trial1796037888630484709 returned 0. Raw guest logs remain compressed. Full arm, counter, host and paired numbers are in results.csv; no result selection rule is applied. No paper edit or benchmark/image rebuild occurred.


## Normal-tier candidate,job3088,2026-11-30

The existing candidate workload runs once for30s,with its original
neighbour and unchanged objects. Previous Native controls and five-pair
cohort remain. The actual graph changes0verified/2trusted to1verified/
1trusted:tcp_close verified,inet_accept trusted. Its unchanged Linux
prefix is rejected before the new receive hook. Both roots load/bind0,
2linked/2restored,publication/restoration errors0/0,refused0,pipelinebugs0.

|Service|Rate|p99ms|
|---|---:|---:|
|apache|55699.48|14.91|
|nginx-peer|11527.73|31.54|

Queue/controller/benchmark/complete rc0;both benchmark commands0,
integrity mismatches0,shutdown0,final socket entries0. Requests1675619,fast-path counter hits1675648,queued bytes7208637696.
Host load1max7.3,runqueue wait57432.698796ms,window30.066688015s/27samples;vCPU sampled span30.066688015s,0finalvCPU samples missing.
Counter/window boundaries and host contention remain. This mixed graph
and single candidate window cannot isolate a verification-layer performance
effect. Raw:/workspaces/store/trees/edit-loop-native/raw/headline-normal-verifier-20261130/apache-service.

## Normal-check source preparation, 2026-12-01

The retained Apache component was loaded with the existing exporter
--verify-only, without a trusted retry, on frozen Native c6426300d8,
4 vCPUs and 2048 MiB. Job 3163 completed with queue and receipt rc0;
rc0 means the diagnostic completed, not that both programs passed.

| Program | Normal result | Instruction | Category | Message |
|---|---|---:|---|---|
| inet_accept | rejected, errno -13 | 5 | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| tcp_close | verified | none | verified | no terminating verifier diagnostic |

tcp_close processes 55 instructions, stack depth 8, with 57718 usec
verification time. inet_accept stops in the unchanged accept prefix before
the receive hook. The common component source now checks sock->sk and the
single READ_ONCE(sk_prot) result before dereferencing either pointer;
the valid-socket accept/reply path is unchanged. This is source preparation,
not an accepted changed-version verdict or a new performance result.
The kernel, checker, image and Native base are unchanged. No cohort is
replayed. The next step is the existing producer followed by normal guest
verification of each resulting component; reply comparisons and a single
matched cohort are pending full verified admission.
Raw: /workspaces/store/trees/edit-loop-native/raw/verifyfast-20261201/baseline-apache-verdicts/verifications.json.

## Normal check after accept guards, job 3176

Job 3176 completed with queue and receipt rc0 on frozen Native
c6426300d8, 4 vCPUs, 2048 MiB, --verify-only and no trusted retry.
The complete, untruncated normal diagnostics report:

| Program | Normal result | Instruction | Category | Message |
|---|---|---:|---|---|
| inet_accept | rejected, errno -13 | 159 | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| tcp_close | verified | none | verified | no terminating verifier diagnostic |

The first accept-prefix guards pass. The next refusal is the nullable
sk_prot read inside the inlined sk_stream_memory_free predicate, after
request matching. The common receive source now retains the original
queued-bytes/sndbuf predicate and optional protocol stream_memory_free
callback, capturing sk_prot once and checking it before dereference.
A null protocol delegates without consuming the request or queuing a reply.
The kernel checker, image and Native base are unchanged.

This is one additional source adjustment, pending a new normal guest
check; it establishes neither full verified admission nor reply equality
for the changed component. The previous version has one verified and one
refused program, so no verified-component cohort is run for this version.
No new throughput or p99 observation exists.
Raw: /workspaces/store/trees/edit-loop-native/raw/verifyfast-20261201/pointer-apache-verdicts/verifications.json.


## Normal check after receive protocol guard, job 3188

The frozen Native c6426300d8 normal check uses 4 vCPUs and 2048 MiB,
--verify-only, with no trusted retry. tcp_close is accepted; inet_accept
is refused at instruction 757, category pointer_provenance. Each component
therefore has one accepted and one refused program. Complete checker text
and program summaries are retained in check-3188/. The reported access is
sk_has_account in kernel/include/net/sock.h:1574, inlined into
sk_wmem_schedule after reply allocation. The common receive source now
checks sk->sk_prot in the same expression before calling the unchanged
allocation-accounting predicate. A null protocol frees the unqueued reply
and delegates the untouched request. This source adjustment has passed
the existing producer host dry run; guest acceptance is pending. No kernel,
checker, image, workload or Native base was changed. No new cohort,
throughput, p99 or reply-comparison result exists for this version.


## Verified-tier cohort 3246, 2026-12-01

Job 3246 (Apache event MPM, wrk 4 threads/32 connections/30 s, nginx Native neighbour on 8081). Native against Native plus the verified component, five alternating 30 s pairs, same Native kernel c6426300d8, 4 vCPU/2048 MiB guest and workload as the 11-30 cohort; package verified-package-apache (image.tsv requests verified for inet_accept and tcp_close; census = check 3243). Output T/raw/verifyfast-20261201/cohort-verified-apache. Returncode 0, complete=True, all five pairs valid=True.

|Arm|primary req/s|primary p99 ms|neighbour req/s|neighbour p99 ms|requests|host load1 max|
|---|---:|---:|---:|---:|---:|---:|
|0 candidate|53354.19|28.86|10581.78|56.52|1605810|19.6|
|0 control|4834.73|76.77|8508.9|59.61|145405|18.42|
|1 candidate|52479.85|33.36|10582.61|59.81|1579035|21.05|
|1 control|5487.8|51.58|8595.83|42.98|165005|21.49|
|2 candidate|59250.28|22.34|12669.13|40.16|1782302|21.12|
|2 control|5439.67|68.88|9211.82|38.59|163687|20.23|
|3 candidate|60954.43|28.96|12214.09|50.16|1834710|21.68|
|3 control|5336.4|53.86|9692.82|37.51|160791|21.89|
|4 candidate|76924.99|12.71|16575.24|24.0|2315028|21.24|
|4 control|5638.04|52.38|10550.88|36.65|169614|22.4|

Medians: Native 5439.67 req/s, Native plus component 59250.28 req/s (per-pair ratios 11.04, 9.56, 10.89, 11.42, 13.64, median 11.036); median paired difference 53810.61 req/s, median paired p99 difference -39.67 ms. Neighbour medians 9211.82 / 12214.09 req/s. Tier counts in all five candidate arms: loaded verified 2, trusted 0, native 0 (inet_accept verified, tcp_close verified); publication/restoration 2/2, errors 0/0, refused 0, pipeline bugs 0; integrity mismatches 0 and every before/after Native-versus-actual reply comparison equal; shutdown 0, final socket entries 0. Candidate fast-path share (hits/requests) 1.0000, 0.9952, 1.0000, 0.9947, 1.0000. Host load1 max 18.4 to 22.4 with vCPU run-queue waits of 6 to 62 s per window and no outlier exclusion; the Native and candidate arms alternate under these conditions, and the paired differences carry that spread.

Earlier 11-30 cohort (trusted inet_accept + tcp_close, nginx package): Native pair medians 8.46k to 14.16k req/s, Native plus component 95.9k to 99.6k req/s (p99 2.3 to 3.1 ms); job 3088 single window with verified tcp_close and trusted inet_accept: 55,699.48 req/s, p99 14.91 ms. The one cohort stands as recorded; no rerun is queued. Rates cross jobs differ by host conditions, so no change is attributed to verification itself.
