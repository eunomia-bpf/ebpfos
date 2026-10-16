// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <linux/capability.h>
#include <grp.h>
#include <stdlib.h>
#include "../rt-live/function_view_resolver.h"
/* Exec has already discarded the privileged parent's address space. Only the
 * view and two coordination pipes survive, as descriptors 3,4,5. */
int main(void)
{
 alarm(30);
 if(setgroups(0,NULL)||setresgid(1000,1000,1000)||setresuid(1000,1000,1000)||prctl(PR_SET_DUMPABLE,1))return 2;
 struct __user_cap_header_struct header={_LINUX_CAPABILITY_VERSION_3,0};struct __user_cap_data_struct caps[2]={};
 if(syscall(SYS_capget,&header,caps)||caps[0].effective||caps[1].effective||caps[0].permitted||caps[1].permitted||caps[0].inheritable||caps[1].inheritable)return 3;
 struct rt_function_view_offer offer={getpid(),3,0};char ack=0;
 if(rt_function_view_transfer(5,&offer,sizeof(offer),1)||rt_function_view_transfer(4,&ack,1,0)||ack!='a')return 4;
 close(3);return 0;
}
