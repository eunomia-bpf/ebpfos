// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <linux/capability.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"capability case %u check %u errno %d\n",index,checks,errno);return 1; } } while (0)
struct caps { uint64_t effective,permitted,inheritable; };
static int get_caps(struct caps *result) {
 struct {uint64_t before;struct __user_cap_data_struct data[2];uint64_t after;} buffer={.before=0x1122334455667788ULL,.after=0x8877665544332211ULL};
 struct __user_cap_header_struct header={.version=_LINUX_CAPABILITY_VERSION_3,.pid=0};
 if(syscall(SYS_capget,&header,buffer.data)||buffer.before!=0x1122334455667788ULL||buffer.after!=0x8877665544332211ULL)return -1;
 result->effective=buffer.data[0].effective|((uint64_t)buffer.data[1].effective<<32);
 result->permitted=buffer.data[0].permitted|((uint64_t)buffer.data[1].permitted<<32);
 result->inheritable=buffer.data[0].inheritable|((uint64_t)buffer.data[1].inheritable<<32);return 0;
}
static int set_caps(struct caps value) {
 struct __user_cap_header_struct header={.version=_LINUX_CAPABILITY_VERSION_3,.pid=0};
 struct __user_cap_data_struct data[2]={{.effective=value.effective,.permitted=value.permitted,.inheritable=value.inheritable},{.effective=value.effective>>32,.permitted=value.permitted>>32,.inheritable=value.inheritable>>32}};
 return syscall(SYS_capset,&header,data);
}
static int child(unsigned index) {
 unsigned checks=0;uid_t uid=5000+index;int keep=index&1;struct caps original,current;
 uint64_t setuid_bit=1ULL<<CAP_SETUID;
 CHECK(get_caps(&original)==0);CHECK(original.effective==original.permitted&&(original.permitted&setuid_bit)&&original.inheritable==0);
 struct __user_cap_header_struct header={.version=0,.pid=0};struct __user_cap_data_struct untouched[2],copy[2];memset(untouched,0xa5,sizeof(untouched));memcpy(copy,untouched,sizeof(copy));
 errno=0;CHECK(syscall(SYS_capget,&header,untouched)==-1&&errno==EINVAL);CHECK(header.version==_LINUX_CAPABILITY_VERSION_3&&memcmp(untouched,copy,sizeof(copy))==0);
 CHECK(setresuid((uid_t)-1,uid,(uid_t)-1)==0);CHECK(get_caps(&current)==0&&current.effective==0&&current.permitted==original.permitted&&current.inheritable==0);
 CHECK(set_caps((struct caps){setuid_bit,original.permitted,0})==0);CHECK(get_caps(&current)==0&&current.effective==setuid_bit&&current.permitted==original.permitted);
 CHECK(setresuid((uid_t)-1,0,(uid_t)-1)==0);CHECK(get_caps(&current)==0&&current.effective==original.permitted&&current.permitted==original.permitted);
 CHECK(prctl(PR_SET_KEEPCAPS,keep)==0);CHECK(prctl(PR_GET_KEEPCAPS)==keep);
 CHECK(setresuid(uid,uid,uid)==0);CHECK(get_caps(&current)==0&&current.effective==0&&current.permitted==(keep?original.permitted:0)&&current.inheritable==0);
 uid_t real,effective,saved;CHECK(getresuid(&real,&effective,&saved)==0&&real==uid&&effective==uid&&saved==uid);
 errno=0;int rc=set_caps((struct caps){setuid_bit,keep?original.permitted:0,0}),raise_error=errno;
 CHECK(keep?(rc==0):(rc==-1&&raise_error==EPERM));
 if(keep) {
  CHECK(get_caps(&current)==0&&current.effective==setuid_bit&&current.permitted==original.permitted);
  CHECK(setresuid(0,0,0)==0);CHECK(get_caps(&current)==0&&current.effective==original.permitted&&current.permitted==original.permitted);
 }else {errno=0;CHECK(setresuid(0,0,0)==-1&&errno==EPERM);CHECK(get_caps(&current)==0&&current.effective==0&&current.permitted==0);}
 CHECK(set_caps((struct caps){0,0,0})==0);CHECK(get_caps(&current)==0&&current.effective==0&&current.permitted==0&&current.inheritable==0);
 errno=0;CHECK(set_caps((struct caps){setuid_bit,0,0})==-1&&errno==EPERM);CHECK(get_caps(&current)==0&&current.effective==0&&current.permitted==0&&current.inheritable==0);
 printf("%u,%u,0,%d,%d,%d,0,0,0,1\n",index,checks,keep,keep,keep?0:raise_error);return fflush(stdout)?2:0;
}
int main(void) {
 puts("case,checks,errors,keepcaps,root_restored,raise_errno,final_effective,final_permitted,final_inheritable,final_raise_errno");if(fflush(stdout))return 2;
 for(unsigned index=0;index<64;index++) {
  pid_t pid=fork();if(pid<0)return 3;if(!pid)_exit(child(index));
  int status;if(waitpid(pid,&status,0)!=pid||!WIFEXITED(status)||WEXITSTATUS(status))return 4;
 }
 return 0;
}
