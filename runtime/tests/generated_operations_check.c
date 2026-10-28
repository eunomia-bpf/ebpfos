// SPDX-License-Identifier: GPL-2.0-only
#include "../link/component_version.h"
#include <bpf/bpf.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
static FILE *checks;
static void check(const char *name,int pass) {
 fprintf(checks,"%s,%d\n",name,!!pass);fflush(checks);
 if(!pass){perror(name);exit(1);}
}
static int object(void) {int fd=open("/dev/v-operations",O_RDWR);check("open_object",fd>=0);return fd;}
static void observe(const char *phase,int fd,long expected) {
 long step=ioctl(fd,0x400,0),other=ioctl(fd,0x401,0);
 printf("%s,%ld,%ld\n",phase,step,other);check(phase,step==expected&&other==49);
}
static struct rt_component_version *version(const char *path,const char *member,const char *field) {
 struct rt_component_version *v=NULL;const char *names[]={member},*fields[]={field};
 check("open_version",!rt_component_version_open(path,names,1,names,1,&v));
 check("generated_table_field",!rt_component_version_add_table_fields(v,"v_ops_callbacks",fields,names,1));
 check("load_version",!rt_component_version_load(v,NULL,"operations_entry_fixture"));return v;
}
int main(void) {
 checks=fopen("/output/checks.csv","w");if(!checks)return 1;fputs("check,passed\n",checks);
 FILE *dev=fopen("/sys/class/misc/v-operations/dev","r");unsigned major,minor;
 check("device_metadata",!!dev);check("device_numbers",fscanf(dev,"%u:%u",&major,&minor)==2);fclose(dev);
 check("device",!mknod("/dev/v-operations",S_IFCHR|0600,makedev(major,minor))||errno==EEXIST);
 check("bpffs",!mount("bpf","/sys/fs/bpf","bpf",0,NULL));
 struct rt_component_version *first=version("/first.o","v_ops_step","step"),
  *next=version("/next.o","v_ops_step","step"),*other=version("/other.o","v_ops_other","other");
 struct rt_component_version *bad=NULL;const char *names[]={"v_ops_step"},*absent[]={"absent"};
 check("open_bad_field",!rt_component_version_open("/first.o",names,1,names,1,&bad));
 check("name_recorded",!rt_component_version_add_table_fields(bad,"v_ops_callbacks",absent,names,1));
 check("missing_btf_field_refused",rt_component_version_load(bad,NULL,"operations_entry_fixture")==-ENOENT);
 rt_component_version_close(bad);
 int original=object();observe("native",original,37);
 int link=rt_component_version_bind_objects(first,NULL);check("bind_generated_table",link>=0);
 int a=object();observe("selected",a,337);observe("retained_native",original,37);
 int competing=rt_component_version_bind_objects(other,NULL);
 check("same_table_owner_refused",competing==-EBUSY);
 check("update",!rt_component_version_update(next,link,first));
 int b=object();observe("updated",b,3337);observe("retained_first",a,337);
 check("pin",!rt_component_link_pin(link,"/sys/fs/bpf/generated"));close(link);
 link=rt_component_link_open("/sys/fs/bpf/generated");check("reopen",link>=0);
 uint32_t maps[2],count=2;check("listed_map_ids",!rt_component_link_tables(link,maps,&count)&&count==1&&maps[0]);
 check("bpftool_listing",!system("/bpftool -j prog show > /output/prog.json && /bpftool -j link show > /output/link.json && /bpftool -j map show > /output/map.json"));
 check("detach",!rt_component_link_detach(link));check("unpin",!unlink("/sys/fs/bpf/generated"));close(link);
 int restored=object();observe("restored",restored,37);observe("retained_updated",b,3337);
 int second_link=rt_component_version_bind_objects(other,NULL);check("bind_other_component",second_link>=0);
 int c=object();check("other_component_selected",ioctl(c,0x400,0)==37&&ioctl(c,0x401,0)==449);
 observe("prior_component_object",b,3337);
 check("detach_other_component",!rt_component_link_detach(second_link));close(second_link);
 int d=object();observe("all_restored",d,37);
 check("retained_other_component",ioctl(c,0x401,0)==449);
 close(d);close(c);close(restored);close(b);close(a);close(original);
 rt_component_version_close(other);rt_component_version_close(next);rt_component_version_close(first);fclose(checks);return 0;
}
