# Final image size and retained boot memory

Question: what image-size and post-boot-memory comparisons with Native can the
existing final-image records establish?

Setup: the four retained configuration sets in the single phobos-vt tree.
[config.json](config.json) names the saved image observations and each guest's
own kernel log. Kernel7538567c23 supplied01-minimal and02-network; c6426300d8
supplied03-filesystems and04-isolation. Reader1924/trial1795317690020302015
returned0, host only. No image was restored, rebuilt or booted for this report.

| Rung | Native bzImage B | AOT bzImage B | AOT/Native | Native ELF B | AOT ELF B | AOT/Native |
|---|---:|---:|---:|---:|---:|---:|
|01-minimal, later observations only|4,146,176|4,404,224|unknown|124,870,864|110,579,552|unknown|
|02-network|4,146,176|5,436,416|1.311188|124,870,864|141,422,224|1.132548|
|03-filesystems|4,842,496|6,484,992|1.339184|147,080,808|168,526,568|1.145809|
|04-isolation, relink1804|5,006,336|6,685,696|1.335447|153,108,960|176,860,424|1.155128|

[image-sizes.csv](image-sizes.csv) retains size/time fields and observation
scope; [image-comparison.csv](image-comparison.csv) keeps ratios separate.
These are compressed boot-file and on-disk ELF sizes, not resident kernel code.
For01, the historical attempt wrote no image-inputs record. Its published
2026-11-19 result has only later observations, including a Native timestamp
after the boot; neither pairing nor a final-image comparison is established,
so the ratios stay blank. Those later numbers are not substituted for the
historical guest inputs. Restoring the retained set can provide a later file
observation, not retroactively establish the old boot's inputs.

02 and03 use their own attempt-start records and differential boot logs.
03's Native later changed during census1899; this table keeps the Native
observed for the boot (mtime_ns1795290648892223769), not the later census input.
04 uses the first Native/AOT fork-pair boots of final-image job1877 and its
saved inputs. Its original20:18 differential boot belongs to the earlier
6,538,240B image and is not relabelled as the6,685,696B relink1804 image.

| Rung | Native early-boot available KiB | AOT early-boot available KiB | AOT reduction KiB | Post-boot MemFree/MemAvailable |
|---|---:|---:|---:|---|
|01-minimal, historical boot|2,039,312|2,026,608|12,704|unrecorded|
|02-network|2,034,644|2,021,844|12,800|unrecorded|
|03-filesystems|2,033,992|2,018,880|15,112|unrecorded|
|04-isolation, final pair|2,033,256|2,016,104|17,152|unrecorded|

[boot-memory.csv](boot-memory.csv) records Linux's `Memory: ... available`
line and reserved KiB. These2GiB guests report that line during early boot,
before init-memory release and workload execution. It is not a post-boot
memory snapshot. The retained boot outputs contain no post-boot /proc/meminfo
snapshot, so a post-boot kernel-memory overhead is unknown for all four rungs.
The `*-memory.json.gz` files describe host/QEMU resource use and cannot fill
that gap. Different clocks, initramfs contents and host resident pages also
prevent turning a QEMU peak-RSS difference into kernel memory.

Conclusion: existing records establish the listed file-size comparisons for
02/03/final04 and early-boot accounting for all four observed boot pairs.
They do not establish post-boot memory cost or01's historical image-size pair.
Missing measurements remain blank; the paper and benchmark settings are unchanged.
