// SPDX-License-Identifier: GPL-2.0-only
/* Reuse the same publication, unprivileged BusyBox launch and group barriers. */
#define PP_UPDATES_TAG "creation"
#define PP_UPDATES_WORKER "/creation-worker"
#define PP_UPDATES_MAIN pp_creation_main
#include "process_updates.cpp"
