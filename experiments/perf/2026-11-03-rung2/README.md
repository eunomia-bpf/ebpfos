# Network follow-up after the real rung-2 B pass

Question: do the previously prepared network workloads match on the passing rung-2 AOT image, and what are their end-to-end native/AOT walls on the existing hardware?

The current TEST record reports B passed at 2026-11-03 01:15 UTC for Native42/AOT45 after callback identity repair 247d244a39. The actual passing receipt is results/rung2-network/current-v6/function-check-function-address/B-status.json, returncode=0. The old function-check/B-status.json remains a historical failure and is not the current dependency authority. config.json is derived from the passing boot configuration; setup.json names the source record, actual kernel versions and copied inputs. This is the retained matched source capture base34d129c5dd1d9c740591bdea02a535227ba6aa82 plus shared drafts, not a clean source snapshot.

Hardware is the same AMD EPYC 7R12 host with 16 visible CPUs, no PCID/INVPCID and unchanged boot-id. The existing guest module uses KVM, host CPU, four vCPUs, 2048 MiB, stable TSC, read-only virtio disk and the same QEMU user-network device as B. Native/AOT images, disk and payload are copied under /workspaces/perf-inputs/2026-11-03-rung2. The RUNG2 and VERIFIER authorities are never modified. No six-number measurement command runs here.

The original B BusyBox, block/console and network cases are reused. The network case verifies virtio-net, a QEMU-gateway ICMP exchange, loopback TCP HTTP and Unix-socket syslog. Its two existing one-second sleeps are retained as functional-control behavior; they preclude interpreting that wall as a network speed result. The exact former rung-1 HTTP case is also reused. It was unsupported there and is tested again only after this real B pass.

The bulk case starts the existing BusyBox httpd in daemon mode and performs eight sequential 8-MiB wget/cmp operations. It transfers 64 MiB of response bodies over guest loopback and validates every byte. The small batch starts the same server and performs 64 requests of a 22-byte body, again with cmp. Server start, client process creation, validation and cleanup-command cost are inside these windows. They are application workflow walls, not isolated TCP, physical-NIC bandwidth or external-network measurements. There is no host listener/port forwarding or retained service.

Daemon CPU is not fully included in BusyBox time's descendant CPU totals because it is detached/reparented. For http, http-bulk and http-small-batch, user/system/context counters describe client/control accounting, not whole-server CPU. trap killall httpd is inside case exit, but daemon exit/reaping is not separately timed or acknowledged. All processes are contained by the disposable guest, which terminates after export.

The two successful preflight boots used the five-case preflight-config.json, with raw labels00-native/aot. The resolved 64-request small-body case was then added to address short-duration quantization. All six cases run in five fresh pairs under config.json, labels01 through05. Arm order alternates and case order rotates identically for each pair. Preflight data are retained separately and never pooled with the main five-pair medians. BusyBox time reports wall/user/system seconds at10-ms display resolution and the same context/fault counters as the rung-1 follow-up. Correctness uses the existing workload_script/compare_output and byte equality for stdout/stderr/console.

Replay with the direct guest/files-map command in ../2026-11-02-rung1/applications/README.md, selecting this config, fresh work/raw directories and cases offset by repetition-1. Run the existing guest with require_tsc=True and the recorded extra_qemu_args; replace the null console backend with one per-arm capture file. Preserve rc on failure and let the guest export all cases. The native image is not replaced by an identity image, and no new runner is added. Raw exports and commands are under results/perf-2026-11-03-rung2. Keep small per-case receipts and remove only redundant serial/archive/controller copies after analysis and CSV publication.

Concrete primary replay (fresh output paths; full-run labels01..05):

```sh
python3 - <<'PYRUN'
import json
from pathlib import Path
from tools.kvm_guest import guest
from tools.eval.whole_image.image_workloads import workload_script
c=json.loads(Path('experiments/perf/2026-11-03-rung2/config.json').read_text())
w=Path('/workspaces/perf-inputs/2026-11-03-rung2/replay'); w.mkdir(parents=True,exist_ok=True)
r=Path('results/perf-2026-11-03-rung2-replay'); r.mkdir(parents=True,exist_ok=True)
for rep in range(1,c['cycles']+1):
    k=rep-1; s=w/f'workloads-{rep}.sh'; s.write_text(workload_script(c['workloads'][k:]+c['workloads'][:k]))
    for arm in (('native','aot') if rep%2 else ('aot','native')):
        label=f'{rep:02d}-{arm}'; args=list(c['extra_qemu_args'])
        args[args.index('null,id=rungconsole')]='file,id=rungconsole,path='+str((r/(label+'-console.bytes')).resolve())
        files={n:Path(f) for n,f in dict(c['files'],**{'workloads.sh':str(s)}).items()}
        guest(w/label,r,Path(c[arm+'_image']),files,'/bin/busybox ln -s busybox /bin/sh\n/bin/busybox sh /workloads.sh\n',label,memory_mib=c['memory_mib'],timeout_seconds=c['timeout_seconds'],extra_qemu_args=args,retire_staging=True,require_tsc=True)
PYRUN
```

## TCP transport and rung-1 application extension

The new tcp-config.json tests the previously unmeasured TCP transport path using unmodified upstream netperf TCP_STREAM and TCP_RR, while reusing the rung-1 256-job applications and OpenSSL/Git/bzip2 plus the prior HTTP round trip/batches. Five fresh paired boots alternate arm order and rotate case order. No new kernel or benchmark harness is introduced. Throughput is Mbit/s; one-byte request/response latency is netperf mean/p50/p99 usec over an established TCP connection, not connection-establishment latency. Timed-mode preflight (-l 5) returned ENOSYS creating its alarm timer on both minimal kernels; the unchanged upstream count mode is used instead: 1 GiB per stream and 65,536 one-byte request/response transactions. Elapsed time is measured by netperf, not assumed from a requested duration. Failed timed receipts remain separate. Latency instrumentation (-j) is used only for TCP_RR and identically on both arms.

Loopback connects to a guest-local netserver. Virtio-net connects through the existing QEMU user-network gateway 10.0.2.2 to a temporary netserver with its control listener bound to the host loopback address (the upstream migrated test uses a temporary wildcard-address data listener). This exercises guest virtio-net plus QEMU/slirp and host TCP; it is not physical NIC capacity or a guest-to-guest link. Record interface traffic counters before/after each case and the host peer lifetime/command. Stop and reap the temporary host process in the same experiment command; retain no listener or host network configuration. Netperf counts successful I/O but does not verify stream contents; byte-comparing HTTP round trips provide the separate content oracle.

Report medians, min/max and paired AOT/native ratios for both transport metrics and application walls, never mix the earlier cohort into these repetitions. Large scatter or opposing paired effects imply an inconclusive performance claim. The load-bearing uncertainty is whether successful HTTP equivalence also yields comparable sustained TCP and small-message behavior on the real passing images; the prior sleep-containing B case and wget workflows cannot answer it. Source-native netperf is preferred over a custom network microbenchmark. Positive evidence supports only these paths; a repeatable slowdown guides mechanism profiling. Raw path: results/perf-2026-11-03-rung2/tcp. A one-pair preflight is kept separate before the five-pair run.

The upstream tools are [netperf](https://github.com/HewlettPackard/netperf), whose [manual](https://github.com/HewlettPackard/netperf/blob/master/doc/netperf.txt) defines TCP_STREAM/TCP_RR, and [lmbench lat_proc](https://github.com/intel/lmbench/blob/master/src/lat_proc.c) for the separate rung-1 process controls. Exact downloaded source commits and build commands are in tcp-setup.json. Sources are unpacked release-style archives on node scratch; neither repository is cloned. Static binaries are retained under /workspaces/perf-inputs/2026-11-03-rung2/tools. Netperf bootstrap uses autogen.sh before configure; lmbench uses headers extracted from the distribution libtirpc-dev package and -fcommon for its legacy definitions. Benchmark sources are unmodified. No kernel is built.

TCP/config replay replaces the earlier six-case replay's config with tcp-config.json and includes c['setup'] before /workloads.sh. Start the recorded foreground host netserver once before the paired guests and terminate/wait it in finally after them. Verify its control socket is listening in /proc/net/tcp before starting the first guest. Preserve the default per-test ephemeral data-socket lifecycle. The underlying direct guest call, image/file mapping, arm order, case rotation, clock checks and per-arm console capture stay identical. Each TCP case writes the full netperf CSV and before/after /proc/net/dev counters to /output. The stable workload stdout reports success only when netperf returns zero and emits a positive numeric rate/elapsed row; content equivalence is checked separately by the application cmp operations.
