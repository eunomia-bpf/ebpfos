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
#ifdef PROTO_CHECKED_STATUS
#include "status-entries.h"
extern long long proto_status_read(struct file *,char *,long long *,U64 *,unsigned) __ksym;
extern long long proto_status_seek(struct file *,U64 *,unsigned) __ksym;
extern int proto_status_sync(struct file *,U64 *,unsigned) __ksym;
extern void bpf_throw(U64) __ksym;
#endif
struct Request request;
SEC("syscall") int call_site(void *ctx){(void)ctx;struct file *file=proto_file_get();if(!file)return 1;U64 target=proto_target(file,request.site);if(request.mode==1)target=proto_target(file,(request.site+1)%3);if(request.mode==2)target++;if(request.mode==3)target=0;
 U64 start=bpf_ktime_get_ns();long long position=0;
#ifdef PROTO_CHECKED_STATUS
 U64 read_packet[]={0,target,1},seek_packet[]={request.offset,request.whence,target,1},sync_packet[]={request.offset,request.whence,0,target,1};
 char bytes[8]={};U64 status;
 if(request.site==0){request.result=proto_status_read(file,bytes,&position,read_packet,sizeof(read_packet));status=read_packet[2];}
 else if(request.site==1){request.result=proto_status_seek(file,seek_packet,sizeof(seek_packet));status=seek_packet[3];}
 else {request.result=proto_status_sync(file,sync_packet,sizeof(sync_packet));status=sync_packet[4];}
 if(status){request.result=-91;request.position=proto_position(file);request.cursor=proto_cursor(file);
#ifndef PROTO_UNRELEASED_ON_FAILURE
 proto_file_put(file);
#endif
 bpf_throw((U64)-91);return 0;}
#else
 if(request.site==0)request.result=proto_read(file,0,0,&position,target);
 else if(request.site==1)request.result=proto_seek(file,request.offset,request.whence,target);
 else request.result=proto_sync(file,request.offset,request.whence,0,target);
#endif
 request.elapsed=bpf_ktime_get_ns()-start;request.position=proto_position(file);request.cursor=proto_cursor(file);proto_file_put(file);return 0;}
char LICENSE[] SEC("license")="GPL";
