// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "abi.h"
typedef unsigned long long U64;
// Opaque nominal handle: no file fields are accessed by this caller.
struct file {};
extern struct file *proto_file_get(void) __ksym;
extern void proto_file_put(struct file*) __ksym;
extern U64 proto_target(struct file*,unsigned) __ksym;
extern long long proto_position(struct file*) __ksym;
extern U64 proto_cursor(struct file*) __ksym;
extern long long proto_read(struct file*,char*,unsigned long,long long*,U64) __ksym;
extern long long proto_seek(struct file*,long long,int,U64) __ksym;
extern long long proto_sync(struct file*,long long,long long,int,U64) __ksym;
struct Request request;
SEC("syscall") int call_site(void *ctx){(void)ctx;struct file *file=proto_file_get();if(!file)return 1;U64 target=proto_target(file,request.site);if(request.mode==1)target=proto_target(file,(request.site+1)%3);if(request.mode==2)target++;if(request.mode==3)target=0;
 U64 start=bpf_ktime_get_ns();long long position=0;
 if(request.site==0)request.result=proto_read(file,0,0,&position,target);
 else if(request.site==1)request.result=proto_seek(file,request.offset,request.whence,target);
 else request.result=proto_sync(file,request.offset,request.whence,0,target);
 request.elapsed=bpf_ktime_get_ns()-start;request.position=proto_position(file);request.cursor=proto_cursor(file);proto_file_put(file);return 0;}
char LICENSE[] SEC("license")="GPL";
