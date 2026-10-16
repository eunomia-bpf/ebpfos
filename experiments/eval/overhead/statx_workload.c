// SPDX-License-Identifier: GPL-2.0-only
// Ordinary statx syscalls on one private tmpfs file, through both lookup routes.
#define _GNU_SOURCE
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <sys/vfs.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <time.h>
#ifndef STATX_MNT_ID_UNIQUE
#define STATX_MNT_ID_UNIQUE 0x00004000U
#endif
static uint64_t ns(void) {
 struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(2);
 return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;
}
static int sample(int fd,const char *path,unsigned which,struct statx *s) {
 unsigned mask=STATX_BASIC_STATS|((which&1)?STATX_MNT_ID_UNIQUE:STATX_MNT_ID);
 return syscall(SYS_statx,(which&2)?AT_FDCWD:fd,(which&2)?path:"",(which&2)?0:AT_EMPTY_PATH,mask,s);
}
static int valid(const struct statx *s,uint64_t ino,unsigned which) {
 unsigned required=STATX_TYPE|STATX_MODE|STATX_NLINK|STATX_UID|STATX_GID|STATX_INO|STATX_SIZE|((which&1)?STATX_MNT_ID_UNIQUE:STATX_MNT_ID);
 return (s->stx_mask&required)==required&&s->stx_mode==(S_IFREG|0600)&&s->stx_nlink==1&&s->stx_uid==getuid()&&s->stx_gid==getgid()&&s->stx_ino==ino&&s->stx_size==8&&s->stx_mnt_id&&
        (s->stx_attributes_mask&STATX_ATTR_MOUNT_ROOT)&&!(s->stx_attributes&STATX_ATTR_MOUNT_ROOT);
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 char path[512],csv[512],name[16];
 if(snprintf(path,sizeof(path),"/tmp/ev-statx-%ld",(long)getpid())>=(int)sizeof(path)||snprintf(csv,sizeof(csv),"%s-statx.csv",argv[1])>=(int)sizeof(csv))return 3;
 int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);if(fd<0)return 4;
 if(write(fd,"ev-statx",8)!=8)return 5;
 struct stat initial;struct statfs fs;if(fstat(fd,&initial)||fstatfs(fd,&fs))return 6;
 FILE *out=fopen(csv,"w");if(!out)return 7;
 fputs("case,route,mount_id_kind,calls,duration_ns,ns_per_call,mount_id,result_mask,filesystem_magic,validation_calls,data_ok\n",out);
 unsigned rounds=50000;
 for(unsigned which=0;which<4;++which) {
  struct statx s;snprintf(name,sizeof(name),"ev-statx-%u",which);if(prctl(PR_SET_NAME,name,0,0,0))return 8;
  if(sample(fd,path,which,&s)||!valid(&s,initial.st_ino,which))return 9;
  uint64_t begin=ns();
  for(unsigned i=0;i<rounds;++i)if(sample(fd,path,which,&s)||!valid(&s,initial.st_ino,which))return 10;
  uint64_t end=ns();
  // Logging is outside the measured loop; it has a different task name.
  if(prctl(PR_SET_NAME,"ev-statx-log",0,0,0))return 11;
  fprintf(out,"%u,%s,%s,%u,%llu,%.3f,%llu,%u,%lx,1,1\n",which,(which&2)?"pathname":"fd-empty-path",(which&1)?"unique":"ordinary",rounds,(unsigned long long)(end-begin),(double)(end-begin)/rounds,(unsigned long long)s.stx_mnt_id,s.stx_mask,(unsigned long)fs.f_type);
 }
 // Bad descriptor and missing pathname must keep ordinary syscall errors.
 struct statx bad;errno=0;if(syscall(SYS_statx,-1,"",AT_EMPTY_PATH,STATX_BASIC_STATS,&bad)!=-1||errno!=EBADF)return 12;
 if(unlink(path))return 13;
 errno=0;if(syscall(SYS_statx,AT_FDCWD,path,0,STATX_BASIC_STATS,&bad)!=-1||errno!=ENOENT)return 14;
 char data[8];if(pread(fd,data,sizeof(data),0)!=8||memcmp(data,"ev-statx",8)||close(fd)||fclose(out))return 15;
 puts("EV_STATX_OK cases=4 timed_calls=200000 calibration_calls=4 errors=EBADF,ENOENT data_ok=1");return 0;
}
