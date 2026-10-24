// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"ownership case %u check %u errno %d\n",index,checks,errno);return 1; } } while (0)
int main(void) {
 int map=bpf_map_create(BPF_MAP_TYPE_ARRAY,"rt_id_storage",sizeof(uint32_t),sizeof(uint64_t),1,NULL);if(map<0)return 2;
 puts("case,checks,errors,uid,gid,mode,bytes,links_after_unlink,anonymous_type");
 for(unsigned index=0;index<64;index++) {
  unsigned checks=0;const char *name="/tmp/rt-id-storage";uid_t uid=100+index;gid_t gid=200+index;
  int fd=open(name,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);CHECK(fd>=0);
  int path=open(name,O_PATH|O_CLOEXEC);CHECK(path>=0);int copy=dup(fd);CHECK(copy>=0);
  unsigned char expected=index+1,byte=0;CHECK(write(fd,&expected,1)==1);CHECK(fchown(fd,uid,gid)==0);CHECK(fchmod(fd,0640)==0);
  struct stat st;CHECK(fstat(fd,&st)==0);CHECK(st.st_uid==uid&&st.st_gid==gid&&st.st_size==1&&(st.st_mode&07777)==0640);
  CHECK(fstat(copy,&st)==0&&st.st_uid==uid&&st.st_gid==gid);
  CHECK(fstatat(path,"",&st,AT_EMPTY_PATH)==0&&st.st_uid==uid&&st.st_gid==gid);
  CHECK(stat(name,&st)==0&&st.st_uid==uid&&st.st_gid==gid);
  CHECK(fstat(map,&st)==0&&(st.st_mode&S_IFMT)==0);
  CHECK(unlink(name)==0);CHECK(fstat(fd,&st)==0&&st.st_nlink==0&&st.st_uid==uid&&st.st_gid==gid);
  CHECK(fstatat(path,"",&st,AT_EMPTY_PATH)==0&&st.st_nlink==0&&st.st_uid==uid&&st.st_gid==gid);
  CHECK(pread(copy,&byte,1,0)==1&&byte==expected);CHECK(close(path)==0);CHECK(close(copy)==0);CHECK(close(fd)==0);
  printf("%u,%u,0,%u,%u,640,1,0,0\n",index,checks,uid,gid);
 }
 return close(map)?3:0;
}
