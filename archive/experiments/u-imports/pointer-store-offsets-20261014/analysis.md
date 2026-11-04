# Typed stored-value offset control

A load-only KVM pair confirms the existing typed-store rule rejects an
interior address as a whole `task_struct` value. A current-task pointer at
offset zero admits; that same pointer displaced by four bytes rejects
`pointer store: incompatible BTF pointee`, after five processed instructions.
Neither program is executed: the tested destination is the real
`task_struct.last_wakee` field, and this control must not mutate it.

This withdraws a suspected missing fixed-offset check. The verifier already
tracks the BTF pointer displacement in its variable-offset state. No kernel
or compiler fix, new function admission, differential execution or manual
annotation is claimed. The production safety-annotation total remains one.

Raw serial/output archives and image/source hashes are compressed under
`results/u-pointer-store-offsets-20261014/`. The actual image hash is
`ab3876d42ecbddc21bed62cc11a64e4af4526d9bbb37c6bedc1ee8b79a4812c9`;
it is separate from the retained image used by the embedded-input group.
[The two cases](data.csv) are extracted from `verdicts.txt` in the retained
output archive. [load.py](load.py) launches only this pair, using the
[control source](../../../../tests/typed-kernel-memory/pointer_store_offsets.cpp).
Canonical images and BTF are referenced in place; verifier limits are unchanged.
