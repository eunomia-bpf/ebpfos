# Actual Native inputs of job 2472

These are the 2,442 runtime archive members produced by transport job 2475 from the immutable package retained by 2474. Concatenate `runtime-inputs.tar.gz.part-0000`, `0001`, `0002` in that order and extract the resulting gzip tar. Archive bytes: 145,590,347. All 842 runtime ELF programs, BTF, maps and package metadata are included; final IR stays on phobos-vt, in `raw/ext4-native-runtime-inputs-2470/ir/`. Paths in original records identify the measured input locations; consumers can rebase locations to the extracted files.

Producer 2470 completed all 692 components. Runtime 2472 completed eleven timed segments, then panicked in an ext4 conversion worker after detach/unload. This package is the actual failed run's input, not a successful reclamation claim. AOT uses the separate existing immutable package retained by 2395, not these Native ABI-adapted objects.
