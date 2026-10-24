// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"sysctl state case %u %s errno %d\n",test,label,errno);}}while(0)
static int same_metadata(const struct stat *a,const struct stat *b)
{return a->st_ino==b->st_ino&&a->st_mode==b->st_mode&&a->st_uid==b->st_uid&&a->st_gid==b->st_gid&&a->st_size==b->st_size;}
int main(void)
{
 const char *path="/proc/sys/kernel/pid_max";
 puts("case,checks,errors,chmod_errno,chown_errno,truncate_errno,metadata_unchanged,data_unchanged");
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0;int first=open(path,O_RDONLY|O_CLOEXEC),second=open(path,O_RDONLY|O_CLOEXEC);
  CHECK("open sysctl aliases",first>=0&&second>=0);if(errors)return 1;
  struct stat before,after;CHECK("query original sysctl metadata",fstat(first,&before)==0&&S_ISREG(before.st_mode));if(errors)return 2;
  char original[64]={0},actual[64]={0};ssize_t length=pread(first,original,sizeof(original)-1,0);
  CHECK("read original sysctl data",length>1&&original[length-1]=='\n');if(errors)return 3;
  CHECK("aliases retain inode metadata",stat(path,&after)==0&&same_metadata(&before,&after)&&fstat(second,&after)==0&&same_metadata(&before,&after));
  errno=0;int rc=chmod(path,0600),mode_error=errno;CHECK("sysctl mode change refuses",rc==-1&&mode_error==EPERM);
  CHECK("mode refusal preserves metadata",stat(path,&after)==0&&same_metadata(&before,&after));
  errno=0;rc=chown(path,1234,1234);int owner_error=errno;CHECK("sysctl owner change refuses",rc==-1&&owner_error==EPERM);
  CHECK("owner refusal preserves metadata",fstat(second,&after)==0&&same_metadata(&before,&after));
  errno=0;rc=truncate(path,0);int truncate_error=errno;CHECK("zero-length sysctl truncate succeeds",rc==0&&truncate_error==0);
  CHECK("truncate preserves inode size mode and owner",stat(path,&after)==0&&same_metadata(&before,&after));
  CHECK("metadata operations preserve content",pread(second,actual,sizeof(actual)-1,0)==length&&!memcmp(original,actual,length));
  CHECK("all positional reads preserve offsets",lseek(first,0,SEEK_CUR)==0&&lseek(second,0,SEEK_CUR)==0);
  CHECK("close sysctl aliases",close(first)==0&&close(second)==0);
  printf("%u,%u,%u,%d,%d,%d,1,1\n",test,checks,errors,mode_error,owner_error,truncate_error);if(errors)return 4;
 }
 return 0;
}
