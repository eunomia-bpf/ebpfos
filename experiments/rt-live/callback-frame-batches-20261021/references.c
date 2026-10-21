// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sched.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
static int released(uint32_t id)
{struct timespec start,now;if(clock_gettime(CLOCK_MONOTONIC,&start))return 1;for(;;){errno=0;int fd=bpf_map_get_fd_by_id(id);if(fd<0)return errno==ENOENT?0:1;if(close(fd)||clock_gettime(CLOCK_MONOTONIC,&now)||now.tv_sec-start.tv_sec>5)return 1;sched_yield();}}
#define REFERENCE_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"map references case %u %s errno %d\n",test,label,errno);}}while(0)
int main(void)
{
 if(mkdir("/reference-bpf",0700)||mount("bpf","/reference-bpf","bpf",0,0))return 2;
 puts("case,checks,errors,value,pinned_removed,outer_removed");
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0;uint32_t key=test%8,outer_key=0,found=0;uint64_t value=100000+test,actual=0;
  LIBBPF_OPTS(bpf_map_create_opts,inner_opts);int inner=bpf_map_create(BPF_MAP_TYPE_ARRAY,"ref_inner",4,8,8,&inner_opts);REFERENCE_CHECK("create inner map",inner>=0);if(inner<0)return 3;
  REFERENCE_CHECK("write owned inner data",bpf_map_update_elem(inner,&key,&value,BPF_ANY)==0);
  struct bpf_map_info inner_info={0},outer_info={0};uint32_t info_size=sizeof(inner_info);REFERENCE_CHECK("read inner map ID",bpf_map_get_info_by_fd(inner,&inner_info,&info_size)==0&&inner_info.id>0);
  LIBBPF_OPTS(bpf_map_create_opts,outer_opts,.inner_map_fd=inner);int outer=bpf_map_create(BPF_MAP_TYPE_ARRAY_OF_MAPS,"ref_outer",4,4,1,&outer_opts);REFERENCE_CHECK("create outer map",outer>=0);if(outer<0)return 4;
  REFERENCE_CHECK("outer acquires inner reference",bpf_map_update_elem(outer,&outer_key,&inner,BPF_ANY)==0);info_size=sizeof(outer_info);REFERENCE_CHECK("read outer map ID",bpf_map_get_info_by_fd(outer,&outer_info,&info_size)==0&&outer_info.id>0&&outer_info.id!=inner_info.id);
  int by_id=bpf_map_get_fd_by_id(inner_info.id);REFERENCE_CHECK("acquire inner descriptor by ID",by_id>=0);if(by_id<0)return 5;
  char path[96];snprintf(path,sizeof(path),"/reference-bpf/map-%u",test);REFERENCE_CHECK("pin inner object",bpf_obj_pin(inner,path)==0);int pinned=bpf_obj_get(path);REFERENCE_CHECK("open pinned object",pinned>=0);if(pinned<0)return 6;
  REFERENCE_CHECK("close original inner descriptor",close(inner)==0);REFERENCE_CHECK("outer retains the same inner ID",bpf_map_lookup_elem(outer,&outer_key,&found)==0&&found==inner_info.id);
  REFERENCE_CHECK("ID descriptor retains inner data",bpf_map_lookup_elem(by_id,&key,&actual)==0&&actual==value);REFERENCE_CHECK("pinned descriptor retains inner data",bpf_map_lookup_elem(pinned,&key,&actual)==0&&actual==value);
  int outer_copy=bpf_map_get_fd_by_id(outer_info.id);REFERENCE_CHECK("acquire outer descriptor by ID",outer_copy>=0);if(outer_copy<0)return 7;
  REFERENCE_CHECK("close original outer descriptor",close(outer)==0);REFERENCE_CHECK("outer duplicate retains inner reference",bpf_map_lookup_elem(outer_copy,&outer_key,&found)==0&&found==inner_info.id);
  REFERENCE_CHECK("unlink pinned object",unlink(path)==0);errno=0;int missing=bpf_obj_get(path),pin_error=errno;REFERENCE_CHECK("removed pin rejects reopen",missing<0&&pin_error==ENOENT);if(missing>=0)close(missing);
  REFERENCE_CHECK("close remaining user descriptors",close(by_id)==0&&close(pinned)==0);
  int retained=bpf_map_get_fd_by_id(inner_info.id);REFERENCE_CHECK("outer alone keeps inner object available",retained>=0);if(retained<0)return 8;
  REFERENCE_CHECK("reacquired inner data survives pin and descriptor removal",bpf_map_lookup_elem(retained,&key,&actual)==0&&actual==value);
  REFERENCE_CHECK("remove outer reference",bpf_map_delete_elem(outer_copy,&outer_key)==0);errno=0;int lookup=bpf_map_lookup_elem(outer_copy,&outer_key,&found),lookup_error=errno;REFERENCE_CHECK("outer slot is now absent",lookup<0&&lookup_error==ENOENT);
  REFERENCE_CHECK("last user descriptor keeps data alive",bpf_map_lookup_elem(retained,&key,&actual)==0&&actual==value);REFERENCE_CHECK("close final inner and outer descriptors",close(retained)==0&&close(outer_copy)==0);
  REFERENCE_CHECK("inner ID disappears after all references drain",released(inner_info.id)==0);REFERENCE_CHECK("outer ID disappears after all references drain",released(outer_info.id)==0);
  printf("%u,%u,%u,%llu,%d,%d\n",test,checks,errors,(unsigned long long)value,pin_error,lookup_error);if(errors)return 9;
 }
 if(umount("/reference-bpf")||rmdir("/reference-bpf"))return 10;
 return 0;
}
