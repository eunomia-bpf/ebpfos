#!/bin/sh
# W1 (item 23): run the producer's C frontend on the rebased-added inputs.
#
# `port` (stage-110) ran the same producer on the *older* projection and got
# 655 compiled / 619 producer_error / 19 source_missing of 1293 source
# functions. The `rebased` and `rebased-added` inputs already carry the
# `fop_flags_t` typedef that `port`'s overlay lacked, so running the same
# stage over `rebased-added` is how the measurement of that fix is obtained -
# no new mechanism, the existing `--lower-stage` path over that stage's own
# `projection.json`.
set -u
T=/workspaces/store/trees/edit-loop-native
python3 experiments/usecases/component-composition/update_stream.py \
  --tree "$T" \
  --plan experiments/usecases/parallel-directory-20261124/producer-plan.csv \
  --out "$T/raw/w1-parallel-directory-rebased-added-20261124" \
  --lower-stage 110 --jobs 8