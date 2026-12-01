# Verified-tier fast paths: BIND, HAProxy, Redis GET (2026-12-01)

Same Native kernel c6426300d8, images and verifier as before; every program below was accepted by the normal verifier load (0 trusted programs) before its cohort. One cohort per service, Native against Native plus the component, 5 alternating 30 s pairs. Raw: T/raw/verifytier2-20261201/ with T=/workspaces/store/trees/edit-loop-native. Per-arm numbers: verified-cohort.csv in each service folder.

## Verifier table (verify-only checks)

| Service | Program | Check job | Result | Insns | Class / fix |
|---|---|---|---|---:|---|
| BIND (TCP 5353, DNS-TCP component) | inet_accept | 3245 | accepted | 203364 processed | same package as Unbound, no separate check |
| BIND | tcp_close | 3245 | accepted | 55 processed | |
| HAProxy | tcp_sendmsg | 3265 | refused | 294 | other: bpf_map_delete_elem refused on SOCKMAP; fix: sock_map_delete_elem on the sockmaps |
| HAProxy | tcp_bpf_recvmsg_parser | 3277 | refused | 444 | offset_bounds: route direction indexes ctrl->eof[]; fix: direction masked to 0/1 |
| HAProxy | tcp_bpf_recvmsg_parser | 3277 (r2) | refused | 242 | pointer_provenance: sk_psock_peek_msg may be NULL; fix: px_next_msg_fin checks it |
| HAProxy | tcp_bpf_recvmsg_parser | r3 (3280) | refused | 201 | pointer_provenance: sk_wq may be NULL in the wait-queue flag update; fix: px_msg_wait_data |
| HAProxy | tcp_sendmsg, tcp_recvmsg, tcp_close, tcp_bpf_recvmsg_parser | 3285 | all 4 accepted | | recorded as verified in every candidate arm |
| Redis GET | inet_accept | 3270 chain (producer 3269 failed on include path) / 3282 | refused | 5 | pointer_provenance: sock->sk and sk_prot unchecked; fix: check where read, callback body reachable from inet_accept |
| Redis GET | inet_accept | 3287 | refused | 324 | pointer_provenance: sk_stream_memory_free reads sk_prot; fix: explicit sk_prot check and wmem predicate as in the nginx receive path |
| Redis GET | inet_accept, tcp_close | 3291 | both accepted | | |

Rows with no instruction count for an accepted program: the verifier log carries no terminating diagnostic. HAProxy programs other than the first rejected one report load_infrastructure in a refused batch (not judged).

## Fixes (component source only)

- HAProxy preamble.h and parser: sock_map_delete_elem for uc_px_hold and uc_px_sock deletes; direction & 1 in px_eof; px_next_msg_fin and px_msg_wait_data replace the kernel's is_next_msg_fin and tcp_msg_wait_data with the same logic plus NULL checks.
- Redis tcp_receive_inputs: receive.h (sk_prot, wmem accounting), inet_accept.c (sk1/prot checks, rc_ready reachable), preamble.h (absolute includes, the relative includes broke after the ORG move), and tcp_receive.py passes --load-verified-tiers when the package requests the verified tier (cohort 3293 ran with 0 verified, 2 trusted because the driver lacked it; its result stays recorded below).

## Results

| Service | Job | Native (median) | Native plus component (median) | Per-pair ratios | Notes |
|---|---|---:|---:|---|---|
| BIND DNS-TCP | 3283 | 641.49 q/s | 8,963.95 q/s | 17.45, 23.34, 11.86, 12.49, 13.97 (median 13.97x) | 0 lost queries, NOERROR 100%, fast-path share 1.0, integrity mismatches 0, tiers 2 verified / 0 trusted; p50 0.139-0.207 vs 0.008-0.016 ms, p99 2.0-2.4 vs 0.77-2.56 ms (DNSperf histogram) |
| HAProxy | 3292 | 17,602.96 req/s (pairs 0,2,3,4) | 10,827.77 req/s | 1.01, 0.60, 0.62, 0.62 | pair 1 candidate guest crashed (see below), cohort complete=false; 4 verified / 0 trusted in the four valid candidates; http failures 0 in all valid arms |
| Redis GET | 3294 | 34,434.07 GET/s | 86,903.62 GET/s | 2.66, 2.42, 2.47, 2.47, 2.45 (median 2.47x) | p99 2.6-2.9 vs 0.58-0.85 ms, tiers 2 verified / 0 trusted, 5/5 pairs valid, integrity mismatches 0, socket entries 0 |
| Redis GET (driver fault, trusted tier) | 3293 | 34,428.15 (pair 0), medians per csv in the raw folder | 93,606.67 (pair 0) | median paired difference +59,178.52 GET/s | candidates loaded 0 verified / 2 trusted; not a verified-tier measurement |

Host load1 max per arm and the vCPU run-queue waits are in the csv files; they vary widely (BIND 5.99-25.59, Redis 4.4-16.64, HAProxy 6.14-8.1). No arm was excluded.

## HAProxy facts (root cause left to a separate task)

- Pair 1 candidate: kernel Oops in the guest, BUG: unable to handle page fault for address 00000000c0000018, RIP ebpfos_operations_resolve+0x43/0xc0, task haproxy PID 111, through __sys_socket; a WARNING at ebpfos_rule_decision_put+0x61/0x70 (haproxy/110) precedes it in the serial log. The run ended "run guest incomplete". Serial log: T/raw/verifytier2-20261201/haproxy-cohort/pair-01-candidate/run-serial.log.gz (the dmesg text); execution-error.txt in the same folder.
- Pairs 2-4: candidate 10.8-10.9k req/s against 17.5-18.0k Native in the same guest configuration; pair 0 is 9,714.82 against 9,635.05. The earlier trusted-tier cohort 3230 measured 4,635.88 against 6,696.65 req/s; Native itself varies 4.6k-18.3k across cohorts on this host. Relay counters in the candidates show helper_errors 0 and 282-325 control skbs per direction. No cause is attributed here.
- No rerun is queued; the cohort ran once.

## BIND scope note

The record for BIND is the TCP 5353 authoritative case (bind-tcp-20261201), which uses the DNS-TCP component; there is no UDP component. The verified package is verified-package-unbound (check 3245, 2 programs accepted), unchanged.
