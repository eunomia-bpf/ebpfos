# Upstream virtio-net under persistent real-application connections

Question: can the retained upstream driver version be loaded, published and
rolled back while HTTP and Redis replication continue on the frozen images?

Producer 2286 reuses the existing release selection (v7.2-rc1 preferred),
image headers and baseline. It emits 101 entries/objects, zero producer
failures and 8,342,440 executable bytes. Source changes are those retained
in final-real-components/virtio-net; this is not an unroll-count variation.
The storage-import repair keeps source literal contents, rather than trying
to resolve their newly generated private names in the frozen kernel.

Jobs 2294 Native and 2295 AOT run the existing 30-second HTTP/Redis workload,
one switch/rollback, host CPU pool 0–3 and the retained two-NIC setup. The
Native arm uses the two-register approved map_create version; AOT uses the
retained syscall-holder version. Both images, Native and applications stay
as built. Each command had a successful dry run.

| Image | Loaded trusted programs | Published/restored entries | Operations maps published/restored | HTTP selected/peer | Redis keys checked/mismatched |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 101 | 96/96 | 6/6 | 63,770/78,808 | 4,000/0 |
| AOT | 101 | 96/96 | 6/6 | 56,804/75,488 | 4,000/0 |

Both receipts return zero with zero publication/restoration errors and zero
pipeline findings. Both application windows pass, with zero HTTP connection
errors and zero continuity failures. A subsequent phase readback finds that
every timed client bin is `before`: cold load/publication took longer than
the original 30-second client window. Thus these requests do not demonstrate
traffic during live or rollback. Publication/restoration succeeded later,
but their concurrent-traffic and performance requirement remains open.
The actual tier is trusted: the receipt's
per-function verified labels do not replace execution_tier or load flags.
Full receipts are transported as *-tx-1-1.json.gz for independent review.

Five successfully loaded entries have no attempted target binding and were
not published: virtnet_cpu_dead, virtnet_cpu_online, virtnet_cpu_down_prep,
virtio_net_driver_init and its init stub. unpublished.csv retains them on
both images. The earlier attribution of all five to absent resident code
is withdrawn: the three CPU callbacks exist in Native ELF text and BTF
(111669/111672/111670), but catalog entry_bindings is empty and the producer
sets text_target=false. The two initialization entries are in init text.
These runs establish 96 entry replacements, not the driver's entire call
surface including CPU hotplug and initialization.

Selected/peer maximum response gaps over the complete window are
181.367/183.547 ms Native and 59.968/74.387 ms AOT. They are application
observations, not isolated switching-pause measurements. Phase events are
host-received serial notifications; transition bins and full host results
remain retained. These single concurrent windows do not establish a speedup.
Host load and guest memory per arm are in host.csv/memory.csv. The driver
runner did not record per-vCPU run-queue wait; that field stays unknown.
The driver counters show positive RX/TX on both actual virtio-net devices,
without recorded dropped/error packet deltas.

Producer disk observations: estimate 6 GiB, volume used 479,683,514,368 bytes
before and 479,816,654,848 after (539,980,652,544 total). The observed change
is 133,140,480 bytes including concurrent writers, and both observations are
below 90%. The previous result/log archive remains in the raw directory.
No paper was edited. Scoped combinations and ext4 remain separate tasks.
