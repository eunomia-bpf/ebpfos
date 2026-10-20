// SPDX-License-Identifier: GPL-2.0-only
#include "api.h"
extern "C" __attribute__((section("syscall"),used)) int wk_crc_entry(wk_crc_request *request){
 if(request->length>8192)return -22;
 request->result=rt_crc_apply(request->length);return request->result?0:-22;
}
