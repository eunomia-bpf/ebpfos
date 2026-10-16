/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
/* C userspace callers use the installed, exported capability UAPI. */
#include <linux/capability.h>
#include <grp.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <stdio.h>
/* Exercise ordinary Linux credentials in the userspace test processes.
 * Prepared views are file capabilities; creation stays privileged. */
static int pp_view_drop_credentials(const char *role,unsigned group)
{
 if(setgroups(0,NULL)||setresgid(1000,1000,1000)||setresuid(1000,1000,1000)||prctl(PR_SET_DUMPABLE,1))return -1;
 struct __user_cap_header_struct header={_LINUX_CAPABILITY_VERSION_3,0};
 struct __user_cap_data_struct data[2]={};uid_t uid,euid,suid;gid_t gid,egid,sgid;
 if(syscall(SYS_capget,&header,data)||getresuid(&uid,&euid,&suid)||getresgid(&gid,&egid,&sgid))return -1;
 unsigned long long effective=data[0].effective|((unsigned long long)data[1].effective<<32);
 unsigned long long permitted=data[0].permitted|((unsigned long long)data[1].permitted<<32);
 unsigned long long inheritable=data[0].inheritable|((unsigned long long)data[1].inheritable<<32);
 int groups=getgroups(0,NULL);
 printf("delegated-credentials,%s,%u,%d,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%d\n",role,group,getpid(),uid,euid,suid,gid,egid,sgid,effective,permitted,inheritable,groups);
 return uid!=1000||euid!=1000||suid!=1000||gid!=1000||egid!=1000||sgid!=1000||effective||permitted||inheritable||groups;
}
