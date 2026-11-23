The three part-aa/ab/ac files concatenate in name order into runtime-inputs.tar.gz. The original full archive stays under raw/ext4-native-runtime-inputs-2381 on phobos.

This archive contains the measured Native component runtime objects, BTF, pool sidecars and original/rebased metadata. The rebased files.json paths name the retained phobos directory; tar members have those relative names. Final IR stays on phobos, outside this runtime archive.
