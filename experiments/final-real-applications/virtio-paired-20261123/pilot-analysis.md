# One Native pair validates the measurement window

Job2322 (source981e878be4) completes both arms. The image arm has90 before
bins; the upstream arm has90 live bins. Each bin is one second for one of
the three application/device series, so both measurement windows span30s.
The upstream receipt is clean:96 entries and6 operation maps published and
restored, trusted101/verified0, zero pipeline/publication/restoration errors.
After rollback, selected HTTP completes14,794 requests, peer HTTP15,493 and
Redis18,566 SETs before the clients stop. Both final4000-key checks match.

| Metric | Image driver | Upstream driver |
| --- | ---: | ---: |
| Selected HTTP requests/s | 3141.267 | 2920.533 |
| Peer HTTP requests/s | 3119.233 | 2991.133 |
| Redis SET/s | 3828.933 | 3661.900 |
| Selected HTTP p99 ms | 3.644346 | 4.236923 |
| Peer HTTP p99 ms | 3.623007 | 4.097197 |
| Redis p99 ms | 3.515040 | 3.944403 |
| Host maximum load1 | 6.30 | 8.78 |

This is a plumbing pilot, not the ten-pair comparison. Its first reducer
excluded responses that straddled the window end; formal runs retain every
request issued during the window, including late completions. Full raw
request timestamps remain available for this pilot.

strace records one publication link-create syscall taking20,410.251ms and
its link-close taking0.097ms. Publication includes preparation/stack scanning
while other tasks continue;20.4s is not a claim that all CPUs stopped for
20.4s. Formal outputs retain the steady-window latency, full switching-window
response gap and these syscall wall times separately, including tracing and
guest scheduling overhead. The pilot's full transactions and samples remain
under raw/driver-upgrade/20261123-virtio-pairs-pilot-native.

The original2294/2295 timed bins were all before, so their traffic does not
establish concurrent live/rollback execution. This pilot corrects that gap.
No image, Native or backend was rebuilt, and no paper was edited.
