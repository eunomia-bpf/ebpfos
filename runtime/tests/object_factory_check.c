// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "../link/component_version.h"
#include <bpf/bpf.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>

static void need(int condition,const char *operation) {if(!condition){perror(operation);exit(1);}}
static int object(void) {int fd=open("/dev/v-operations",O_RDWR);need(fd>=0,"open");return fd;}
static void observe(const char *phase,int fd,long expected)
{
 long value=ioctl(fd,0x400,0),other=ioctl(fd,0x401,0);
 printf("%s,%ld,%ld\n",phase,value,other);
 need(value==expected&&other==49,"object selection");
}
static struct rt_component_version *version(const char *path,const char *label)
{
 struct rt_component_version *version=NULL;const char *names[]={"v_ops_step"},*fields[]={"step"};
 need(!rt_component_version_open(path,names,1,names,1,&version),"version open");
 need(!rt_component_version_add_table_fields(version,"v_ops_callbacks",fields,names,1),"fields");
 char logs[128];snprintf(logs,sizeof(logs),"/output/%s-verifier",label);
 need(!rt_component_version_load(version,logs,"operations_entry_fixture"),"version load");
 struct bpf_prog_info info={};uint32_t size=sizeof(info);
 need(!bpf_prog_get_info_by_fd(rt_component_version_program(version,0),&info,&size),"program info");
 need(info.tier==BPF_PROG_TIER_VERIFIED&&info.jited_prog_len,"verified program");
 printf("program,%s,verified,%u\n",label,info.jited_prog_len);return version;
}
int main(void)
{
 setvbuf(stdout,NULL,_IOLBF,0);
 FILE *dev=fopen("/sys/class/misc/v-operations/dev","r");unsigned major=0,minor=0;
 need(dev&&fscanf(dev,"%u:%u",&major,&minor)==2,"device metadata");fclose(dev);
 need(!mknod("/dev/v-operations",S_IFCHR|0600,makedev(major,minor))||errno==EEXIST,"device");
 struct rt_component_version *old=version("/first.o","old"),*next=version("/next.o","new");
 int original=object();observe("original_native",original,37);
 int link=rt_component_version_bind_objects(old,NULL);need(link>=0,"bind factory");
 int a=object();observe("first_object",a,337);
 need(!rt_component_version_update(next,link,old),"upgrade factory");
 int b=object();observe("new_object",b,3337);observe("old_object_retained",a,337);
 need(!rt_component_version_update(old,link,next),"return factory");
 int c=object();observe("returned_factory_new_object",c,337);
 observe("new_object_after_factory_return",b,3337);observe("old_object_after_return",a,337);
 int alias=dup(b);need(alias>=0,"transfer reference");close(b);
 /* An object, rather than the controller's program handle, retains code. */
 rt_component_version_close(next);next=NULL;
 observe("new_object_after_version_close",alias,3337);
 need(!rt_component_link_detach(link),"detach factory");close(link);
 rt_component_version_close(old);old=NULL;
 observe("old_object_after_detach_and_handle_close",a,337);
 observe("new_alias_after_detach_and_handle_close",alias,3337);
 int restored=object();observe("native_factory_restored",restored,37);
 close(alias);close(c);close(a);close(original);close(restored);
 puts("object factory: fixed methods, reference transfer, retained code and return passed");return 0;
}
