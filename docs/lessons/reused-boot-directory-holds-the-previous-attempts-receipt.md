# A reused boot directory holds the previous attempt's receipt

Measured 2026-11-15, job 891. The candidate boot directory
`<tree>/raw/aot-candidate-boot/candidate-boot/` is reused in place. After the
network image died before printing a kernel byte, that directory held:

    candidate-boot-serial.log.gz   01:10    199 B   SeaBIOS lines only
    candidate-boot-export.json.gz 17:17    stale    "guest completion marker",
                                                     returncode 0,
                                                     elapsed 2.47 s
    candidate-boot-output.tar.gz   17:17    stale    the previous boot's /output

Read the export receipt alone and the boot looks good: QEMU exited zero, a
completion marker, plausible timings -- all from the 17:17 attempt. Read the
serial alone and it obviously failed. Both were in the same folder.

    python3 -c "
    import gzip,json,sys
    p='candidate-boot-export.json.gz'
    d=json.loads(gzip.decompress(open(p,'rb').read()))
    print({k:v for k,v in d.items() if k!='argv'})"

## The rule

Before quoting any receipt from a boot directory, compare **every** file's mtime
against the attempt's start. The fresh files are the ones the run wrote; anything
older belongs to an earlier attempt that happened to use the same path.

The boot's own verdict is also not the exit code, and not the presence of an
export: `tools/aot/candidate.py` decides on the serial transcript needing
`RT_COMPONENT_COMPLETE` and no `BUG:`/`Oops:`/`Kernel panic` line. A 199-byte
serial means the kernel never printed -- which is a failure whatever the export
says.

PERF hit the same thing independently (jobs 957/958) and noted it in
`experiments/perf/attribution/analysis.md`: "The old packed export record in that
reused directory describes the previous 17:17 boot, not this attempt."

On November26, queued original-witness report1878 selected zero counter entries
although its dry-run selected one: another target rebound the shared default
original package to tcp_poll before the queued report read it. The outer replay
returned0 but its inner load returned1 with empty origins, so this was no
ordinary/site verdict. Original preparation now accepts the existing explicit
--switch-package parent as its binding work, leaving the default consumers
unchanged. The counter target uses one stable input package under its own
target name; no kernel/image/source copy or new call-path check is involved.
Evidence is next11-counter/original-site-1878 in the case2 experiment directory.
