// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "lifecycle.h"
enum ev_live_command_kind {EV_LR_STREAM=1,EV_LR_BATCH,EV_LR_OPEN,EV_LR_FINISH,EV_LR_STATE,EV_LR_CLOSE};
enum ev_live_phase {EV_LR_READY=1,EV_LR_STREAM_BEGIN,EV_LR_STREAM_DONE,EV_LR_BATCH_DONE,EV_LR_OPENED,EV_LR_COMMITTED,EV_LR_STATE_SAMPLE,EV_LR_CLEANUP};
struct ev_live_command {uint64_t operation,sequence,rounds;};
struct ev_live_sample {
 uint64_t phase,sequence,pid,arena,begin_ns,end_ns,transactions,snapshots,checksum;
 uint64_t transaction_ns,wait_ns,open_ns,finish_ns;
 int64_t vmas,remaining;
 uint64_t data_ok;
};
