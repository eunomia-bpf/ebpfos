// SPDX-License-Identifier: GPL-2.0-only
#include "../link/component_version.h"
#include <bpf/bpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mount.h>
#include <unistd.h>
static FILE *logfile;
static void check(const char *name,int passed) {
 fprintf(logfile,"%s,%d\n",name,!!passed);fflush(logfile);
 if(!passed){perror(name);exit(1);}
}
static void values(const char *phase,long step) {
 FILE *f=fopen("/proc/rt_minimal_probe","r");long a=0,b=0,c=0;
 check("probe_open",!!f);
#ifdef NATIVE_ENTRY_NAMES
 long copy=0;check("probe_read",fscanf(f,"%ld,%ld,%ld,%ld",&a,&b,&c,&copy)==4);
 check("all_native_targets",copy==199+step);
#else
 check("probe_read",fscanf(f,"%ld,%ld,%ld",&a,&b,&c)==3);
#endif
 fclose(f);
 fprintf(stdout,"%s,%ld,%ld,%ld\n",phase,a,b,c);
 check(phase,a==199+step && b==9+step && c==14);
}
int main(void) {
 const char *members[]={"rt_min_a","rt_min_b","rt_min_bridge","rt_min_noinstr"};
 const char *entries[]={"rt_min_a","rt_min_b"},*isolated[]={"rt_min_c"};
 struct rt_component_version *first=NULL,*next=NULL,*single=NULL;
 logfile=fopen("/output/checks.csv","w");if(!logfile)return 1;fputs("check,passed\n",logfile);
 check("bpffs",!mount("bpf","/sys/fs/bpf","bpf",0,NULL));
 check("open_first",!rt_component_version_open("/joined.o",members,4,entries,2,&first));
 check("open_next",!rt_component_version_open("/changed.o",members,4,entries,2,&next));
 check("open_single",!rt_component_version_open("/single.o",isolated,1,isolated,1,&single));
 const char *fields[]={"first","second"};
 check("first_table",rt_component_version_add_table_fields(first,"rt_min_operations",fields,entries,2)>=0);
 check("next_table",rt_component_version_add_table_fields(next,"rt_min_operations",fields,entries,2)>=0);
#ifdef NATIVE_ENTRY_NAMES
 check("first_native_a",!rt_component_version_add_target(first,"rt_min_a","rt_min_native_a"));
 check("first_native_copy",!rt_component_version_add_target(first,"rt_min_a","rt_min_native_copy_a"));
 check("first_native_b",!rt_component_version_add_target(first,"rt_min_b","rt_min_native_b"));
 check("next_native_a",!rt_component_version_add_target(next,"rt_min_a","rt_min_native_a"));
 check("next_native_copy",!rt_component_version_add_target(next,"rt_min_a","rt_min_native_copy_a"));
 check("next_native_b",!rt_component_version_add_target(next,"rt_min_b","rt_min_native_b"));
#endif
 check("load_first",!rt_component_version_load(first,"/output/first-logs","minimal_components_fixture"));
 check("load_next",!rt_component_version_load(next,"/output/next-logs","minimal_components_fixture"));
 check("load_single",!rt_component_version_load(single,"/output/single-logs","minimal_components_fixture"));
 values("native",1);
 int one=rt_component_version_link(first,"minimal_components_fixture");check("link_joined",one>=0);
 int other=rt_component_version_link(single,"minimal_components_fixture");check("link_separate",other>=0);
 values("first",1);
 check("update_joined",!rt_component_version_update(next,one,first));values("changed",11);
 check("pin",!rt_component_link_pin(one,"/sys/fs/bpf/minimal"));close(one);
 one=rt_component_link_open("/sys/fs/bpf/minimal");check("reopen",one>=0);values("pinned",11);
 check("detach_joined",!rt_component_link_detach(one));values("restored",1);
 check("unpin",!unlink("/sys/fs/bpf/minimal"));close(one);
 check("detach_separate",!rt_component_link_detach(other));close(other);
 rt_component_version_close(single);rt_component_version_close(next);rt_component_version_close(first);
 fclose(logfile);return 0;
}
