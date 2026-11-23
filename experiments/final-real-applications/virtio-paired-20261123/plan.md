# Upstream virtio-net paired windows

The original control's timed client bins all precede live. Keep the same
two-NIC HTTP/Redis workload, twelve client workers, four vCPUs/host pool 0–3,
2048 MiB and 30-second measured duration. Fix the experiment's window:
requests start before cold preparation, the upstream measurement starts at
the live receipt, and rollback occurs after that measured duration. Requests
continue through rollback and the existing five-second hold/grace. The image
arm measures the unchanged image driver. Each image runs ten alternating
image/upstream pairs, with all byte, replication and connection checks kept.

The frozen loader is observed with the installed strace, restricted to bpf
and close calls in its own process. Link-create and matching link-close wall
times are reported, including tracing and guest scheduling overhead; they
are not an isolated measurement of stopped CPU time. Raw per-request times
retain the application-visible response gaps across all transitions.

One-pair pilot precedes the two ten-pair jobs. No image, Native, kernel,
application executable or toolchain rebuild. Source producer job2308 is
paused at both its queue wrapper and its real child process group1693354;
the paired measurement has priority. Its large unbound ELF intermediates
can be gzip-retained at the same path: the existing ELF/frame/pack readers
already accept gzip. Final load IR and all decoded object bytes stay intact.

Five loaded-but-unbound entries are recorded separately. Three are resident
CPU callbacks marked table-only by the producer; two are init entries. The
current package does not establish replacement of the CPU-hotplug surface.
No paper edits or tuning for better results.
