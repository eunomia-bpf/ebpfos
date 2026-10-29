// SPDX-License-Identifier: GPL-2.0-only
#include "../link/component_version.h"
#include <sys/mount.h>
#include <bpf/bpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>
static FILE *checks;
static void check(const char *name,int pass){fprintf(checks,"check,%s,%d\n",name,!!pass);fflush(checks);if(!pass){perror(name);exit(1);}}
static void values(const char *phase,unsigned long scale)
{
 FILE *f=fopen("/proc/rt_pointer_core","r");unsigned long a,b,alias;
 check("open_probe",!!f);check("read_probe",fscanf(f,"%lu,%lu,%lu",&a,&b,&alias)==3);fclose(f);
 printf("%s,%lu,%lu,%lu\n",phase,a,b,alias);
#ifdef PC_POINTER_READ
 unsigned long retained=1;
#else
 unsigned long retained=0;
#endif
 check(phase,a==5+3+scale*19&&b==11+7+scale*23+retained&&alias==5+11+scale*19);
}
int main(int argc,char **argv)
{
 checks=fopen("/output/checks.csv","w");if(!checks)return 1;fputs("kind,check,passed\n",checks);
 if(argc==2&&!strcmp(argv[1],"--native")){values("native_oracle",3);fclose(checks);return 0;}
 const char *members[]={"rt_pointer_core"};struct rt_component_version *version=NULL;
 check("open",!rt_component_version_open("/core.o",members,1,members,1,&version));
 check("load",!rt_component_version_load(version,"/output/logs","pointer_core_fixture"));
#ifdef PC_POINTER_READ
 struct bpf_prog_info info={};unsigned int bytes=sizeof(info);
 check("program_info",!bpf_prog_get_info_by_fd(rt_component_version_program(version,0),&info,&bytes));
 check("verified_type",info.type==BPF_PROG_TYPE_TRACING);check("verified_tier",info.tier==BPF_PROG_TIER_VERIFIED);
#endif
 values("native",1);
 int link=rt_component_version_link(version,"pointer_core_fixture");check("link",link>=0);values("relocated",3);
 check("bpffs",!mount("bpf","/sys/fs/bpf","bpf",0,NULL));check("pin",!rt_component_link_pin(link,"/sys/fs/bpf/pointer"));close(link);
 link=rt_component_link_open("/sys/fs/bpf/pointer");check("reopen",link>=0);values("pinned",3);
 check("detach",!rt_component_link_detach(link));values("restored",1);check("unpin",!unlink("/sys/fs/bpf/pointer"));close(link);
 rt_component_version_close(version);fclose(checks);return 0;
}
