// SPDX-License-Identifier: GPL-2.0-only
/* Host transport diagnostics: execute libbpf, intercept only its syscall. */
#include <bpf/bpf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <stddef.h>
#include <stdlib.h>
static union bpf_attr captured;
static unsigned int calls;
long syscall(long number,...)
{
 va_list ap;va_start(ap,number);int command=va_arg(ap,int);
 const union bpf_attr *attributes=va_arg(ap,const union bpf_attr *);size_t size=va_arg(ap,size_t);va_end(ap);
 if(number!=__NR_bpf||command!=BPF_LINK_UPDATE||size>sizeof(captured))abort();
 memset(&captured,0,sizeof(captured));memcpy(&captured,attributes,size);++calls;return 0;
}
static void check(const char *name,int okay)
{ printf("%s,%d\n",name,okay);if(!okay)exit(1); }
struct old_options {
 size_t sz;__u32 flags,old_prog_fd,old_map_fd;
 struct {__u32 count;const int *prog_fds,*old_prog_fds;__u32 operations_count;const int *operations_fds,*old_operations_fds;}entry;
};
int main(void)
{
 int programs[]={11,12},old_programs[]={21,22};
 puts("check,passed");
 LIBBPF_OPTS(bpf_link_update_opts,options,.flags=BPF_F_REPLACE,
  .entry.count=2,.entry.prog_fds=programs,.entry.old_prog_fds=old_programs,
  .entry.migration_prog_fd=31,.entry.reverse_prog_fd=32);
 check("new_options_submit",bpf_link_update(17,0,&options)==0&&calls==1);
 check("callback_fds",captured.link_update.entry.migration_prog_fd==31&&captured.link_update.entry.reverse_prog_fd==32);
 check("entry_arrays",captured.link_update.entry.count==2&&captured.link_update.entry.prog_fds==(unsigned long)programs&&captured.link_update.entry.old_prog_fds==(unsigned long)old_programs);
 check("link_and_flags",captured.link_update.link_fd==17&&captured.link_update.flags==BPF_F_REPLACE);
 struct old_options old={.sz=sizeof(old),.flags=BPF_F_REPLACE,.entry={.count=2,.prog_fds=programs,.old_prog_fds=old_programs}};
 check("old_size_boundary",sizeof(old)==offsetof(struct bpf_link_update_opts,entry.migration_prog_fd));
 check("old_options_submit",bpf_link_update(18,0,(void *)&old)==0&&calls==2);
 check("old_options_zero_callbacks",!captured.link_update.entry.migration_prog_fd&&!captured.link_update.entry.reverse_prog_fd);
 check("old_options_preserve_arrays",captured.link_update.link_fd==18&&captured.link_update.entry.count==2&&captured.link_update.entry.prog_fds==(unsigned long)programs);
 return 0;
}
