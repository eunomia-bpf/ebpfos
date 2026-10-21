// SPDX-License-Identifier: GPL-2.0-only
#include <stdatomic.h>
struct lazyfork_window {atomic_uint ready,copied,locked,child_done,private_written,shared_written,restored;};
