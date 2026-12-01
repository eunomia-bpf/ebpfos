Update15:45 decision applied:1395 starts at16:08:46 after1356/1386 Native
guests finish. The only existing QEMU consumers at that instant use aot.bzImage;
AOT census1331 reads that image and unchanged native.o, not native.bzImage.
Only the Native slot is replaced. The concurrent census exposure is recorded;
this stock cohort is not labelled quiet. The older all-three-jobs wording
below is historical scheduling preparation, superseded by this actual run.

# Single-base stock transition handoff (RQ6)

Use the existing maintainer transport that restored the c642 inputs at09:22.
The exact c642 Native slot to restore after the stock cohort is
um760:/srv/archive/ebpfos-images/phobos-vt/04-isolation/inputs/native.bzImage ->
will:/workspaces/store/trees/edit-loop-native/inputs/native.bzImage.
The direct will SSH path to um760 still times out (bounded10s test,rc255).
The stock source is the official image deb in stock-linux-20261124/config.json;
extract only boot/vmlinuz-7.1.8-070108-generic into that single active slot,
with no second on-disk boot binary or kernel tree. No base is changed during
current1331/1356/1386 or any timed cohort. The archived c642 copy stays off will.

Matching prebuilt overlay is ready at inputs/stock-modules/overlay.ko with
recorded empty dependency list. commands.json table_commands retains the
four dry-run0 exact per-app/libbpf cohort commands. Run those in stock mode
alone, capture actual uname/boot path/config/modules and host scheduling,
then restore the exact archived Native slot before quiet Native/AOT pairs.
This is a concrete transfer/run handoff, not an maintainer approval request.
