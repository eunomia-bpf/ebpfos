# A receipt's contents can belong to an earlier attempt

A durable path is not evidence that its *content* describes the run you are
citing it for. On 2026-11-14 the composition analysis reported
`inputs/export/batch-006/receipt.json` as the invocation of the running export
batch, including its `returncode 0`, and from that success concluded the batch
had completed. The file's mtime is **2026-11-13 14:54:36**, before the job that
was running (`799`) had started: it is the *previous* attempt's receipt. Its
parameters (`--memory-mib 4096 --load-jobs 0`) did agree with the live capture;
only the success did not carry over. The same paragraph had also extrapolated a
guest size and a concurrency count from a different cohort's command line
(`controls.py --jobs $(os.cpu_count())`, 2 GiB) rather than from this run.

## Rule

When citing a file for a claim about a run:

- Check the file's mtime against the run's start, not only its contents. A
  receipt written before the run is the previous attempt's.
- Distinguish what the file can support. Parameters may carry over between
  attempts; a return code, a completion or a count ties to one attempt.
- Prefer a retained identity that names its own scope and timestamp over a path
  under `/var/tmp` that disappears. The corrected citation here is
  `raw/kops-export-batch006-command-20261114T044632Z.json`, which records the
  argv, the image, the capture's mtime and an explicit sentence that the prior
  receipt's `rc 0` "is not a result for this live batch".
- Read the producer's clamps before inferring concurrency from a command line.
  Here `tools/aot/census_export` clamps `--jobs` to `guest_capacity` for the
  outer batch width, and `runtime/aot/image_export.c` clamps its own workers to
  one per 1,536 MiB of guest RAM, so a host-core count on a command line is not
  the number of processes in one guest.

## Related

A second instance in the same exchange: the claim row's evidence pin named a
commit that predated the caveat the row stated. Both were the same failure -
citing an artifact for something it did not say - which is why the timestamp is
now checked alongside the content.