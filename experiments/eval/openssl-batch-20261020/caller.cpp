// SPDX-License-Identifier: GPL-2.0-only
#include "api.h"
extern "C" __attribute__((section("syscall"),used))
int wk_sha_entry(struct wk_sha_request *request) {
 unsigned command=request->command;
 if(command>>17 || (command&255)>128)return -22;
 request->result=rt_sha_apply(command);
 return request->result?0:-22;
}
