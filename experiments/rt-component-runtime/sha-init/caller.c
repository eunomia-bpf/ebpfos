/* SPDX-License-Identifier: GPL-2.0-only */
#include "bound.h"
/* Compile the caller independently of the published implementation. Its
 * result and memory behavior must not be inferred from one resident version. */
extern unsigned rt_sha_apply(unsigned algorithm);
__attribute__((section("syscall"),used))
int rt_sha_bound_entry(struct rt_sha_bound_request *request)
{
 if(request->algorithm>1)return -22;
 request->before=rt_sha_apply(request->algorithm);
 request->after=rt_sha_apply(request->algorithm^1);
 return 0;
}
