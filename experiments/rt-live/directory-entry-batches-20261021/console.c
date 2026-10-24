// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
struct entry {uint64_t inode;int64_t offset;unsigned short length;unsigned char type;char name[];};
struct scan {unsigned mask,count;off_t first_cookie;unsigned first_bit;};
static int scan_directory(int fd,const char *const *names,unsigned expected,struct scan *out)
{
 memset(out,0,sizeof(*out));
 for(unsigned call=0;call<32;call++){
  struct {uint64_t before;unsigned char bytes[64];uint64_t after;} buffer;
  memset(&buffer,0xa5,sizeof(buffer));
  ssize_t n=syscall(SYS_getdents64,fd,buffer.bytes,sizeof(buffer.bytes));
  if(n<0||buffer.before!=UINT64_C(0xa5a5a5a5a5a5a5a5)||buffer.after!=UINT64_C(0xa5a5a5a5a5a5a5a5))return -1;
  if(!n)return out->mask==expected?0:-1;
  for(size_t at=0;at<(size_t)n;){
   struct entry *entry=(void *)(buffer.bytes+at);size_t header=__builtin_offsetof(struct entry,name);
   if((size_t)n-at<header+1||entry->length<header+1||entry->length>(size_t)n-at||
      !memchr(entry->name,0,entry->length-header)||!entry->inode||entry->offset<=0)return -1;
   unsigned index=0;while(index<8&&names[index]&&strcmp(entry->name,names[index]))index++;
   if(index==8||!names[index]||(out->mask&(1u<<index)))return -1;
   unsigned type=index<2||!strcmp(entry->name,"sub")?DT_DIR:!strcmp(entry->name,"sym")?DT_LNK:DT_REG;
   if(entry->type!=type)return -1;
   if(!out->count){out->first_cookie=entry->offset;out->first_bit=1u<<index;}
   out->mask|=1u<<index;out->count++;at+=entry->length;
  }
 }
 return -1;
}
#define CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"directory case %u %s errno %d\n",test,label,errno);}}while(0)
int main(void)
{
 const char *root="/output/rt-tmpfs";
 if(mkdir(root,0700)||mount("rt-tmpfs",root,"tmpfs",MS_NOSUID|MS_NODEV|MS_NOEXEC,"mode=0700,size=2m")){perror("tmpfs setup");return 1;}
 puts("case,checks,errors,initial_entries,mutated_entries,final_entries,read_bytes,unlinked_bytes,seek_resume_entries");
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0;char path[128];snprintf(path,sizeof(path),"%s/case-%u",root,test);
  CHECK("create private directory",mkdir(path,0700)==0);int directory=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
  CHECK("open directory descriptor",directory>=0);if(errors)return 2;
  int first=openat(directory,"first",O_RDWR|O_CREAT|O_EXCL|O_CLOEXEC,0600);
  int second=openat(directory,"second",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
  CHECK("create two private files",first>=0&&second>=0);if(errors)return 3;
  uint64_t payload[8],actual[8];for(unsigned i=0;i<8;i++)payload[i]=UINT64_C(0x1234567800000000)+test*8+i;
  CHECK("write complete held-file payload",write(first,payload,sizeof(payload))==sizeof(payload));
  CHECK("close second file",close(second)==0);
  CHECK("create symlink and child directory",symlinkat("first",directory,"sym")==0&&mkdirat(directory,"sub",0700)==0);
  struct stat info;CHECK("directory retains permissions and type",fstat(directory,&info)==0&&(info.st_mode&0777)==0700&&S_ISDIR(info.st_mode));
  unsigned char guard[32];memset(guard,0xa5,sizeof(guard));errno=0;ssize_t n=read(directory,guard,sizeof(guard));int error=errno;
  unsigned char canary[32];memset(canary,0xa5,sizeof(canary));
  CHECK("ordinary directory read refuses without writing",n==-1&&error==EISDIR&&!memcmp(guard,canary,sizeof(guard)));
  errno=0;n=syscall(SYS_read,directory,NULL,32);error=errno;
  CHECK("unmapped output still returns directory error",n==-1&&error==EISDIR);
  errno=0;n=syscall(SYS_read,directory,NULL,0);error=errno;
  CHECK("zero count still returns directory error",n==-1&&error==EISDIR);
  void *protected=mmap(NULL,4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK("map inaccessible output page",protected!=MAP_FAILED);
  errno=0;n=syscall(SYS_read,directory,protected,32);error=errno;
  CHECK("protected output still returns directory error",n==-1&&error==EISDIR);CHECK("remove inaccessible output page",munmap(protected,4096)==0);
  errno=0;n=syscall(SYS_read,directory,(void *)(uintptr_t)-4096,32);error=errno;
  CHECK("invalid address refuses before callback",n==-1&&error==EFAULT);
  CHECK("failed reads preserve directory position",lseek(directory,0,SEEK_CUR)==0);
  const char *before[]={".","..","first","second","sym","sub",NULL};struct scan initial,repeated,resumed,mutated,empty;
  CHECK("enumerate all names and types",scan_directory(directory,before,63,&initial)==0&&initial.count==6);
  CHECK("rewind directory",lseek(directory,0,SEEK_SET)==0);
  CHECK("rewind preserves names and first cookie",scan_directory(directory,before,63,&repeated)==0&&repeated.first_cookie==initial.first_cookie&&repeated.first_bit==initial.first_bit);
  CHECK("seek saved directory cookie",lseek(directory,initial.first_cookie,SEEK_SET)==initial.first_cookie);
  CHECK("saved cookie resumes at remaining names",scan_directory(directory,before,63^initial.first_bit,&resumed)==0&&resumed.count==5);
  CHECK("remove and rename directory entries",unlinkat(directory,"second",0)==0&&renameat(directory,"first",directory,"renamed")==0);
  int third=openat(directory,"third",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);CHECK("insert a fresh directory entry",third>=0&&close(third)==0);
  CHECK("hard link retains held inode",linkat(directory,"renamed",directory,"alias",0)==0&&fstat(first,&info)==0&&info.st_nlink==2);
  char target[16]={0};CHECK("rename preserves symlink text",readlinkat(directory,"sym",target,sizeof(target))==5&&!memcmp(target,"first",5));
  errno=0;int dangling=openat(directory,"sym",O_RDONLY|O_CLOEXEC);error=errno;
  CHECK("old symlink target is absent",dangling==-1&&error==ENOENT);
  CHECK("rewind changed directory",lseek(directory,0,SEEK_SET)==0);
  const char *after[]={".","..","renamed","third","sym","sub","alias",NULL};
  CHECK("enumerate changed names without stale entries",scan_directory(directory,after,127,&mutated)==0&&mutated.count==7);
  struct stat alias;CHECK("renamed names identify same inode",fstatat(directory,"alias",&alias,0)==0&&alias.st_ino==info.st_ino);
  CHECK("held descriptor reads through renamed inode",pread(first,actual,sizeof(actual),0)==sizeof(actual)&&!memcmp(actual,payload,sizeof(actual)));
  CHECK("unlink both names while descriptor lives",unlinkat(directory,"renamed",0)==0&&unlinkat(directory,"alias",0)==0&&fstat(first,&info)==0&&info.st_nlink==0);
  CHECK("unlinked held inode retains payload",pread(first,actual,sizeof(actual),0)==sizeof(actual)&&!memcmp(actual,payload,sizeof(actual)));
  CHECK("remove remaining children",unlinkat(directory,"third",0)==0&&unlinkat(directory,"sym",0)==0&&unlinkat(directory,"sub",AT_REMOVEDIR)==0);
  CHECK("rewind empty directory",lseek(directory,0,SEEK_SET)==0);
  const char *dots[]={".","..",NULL};CHECK("only dot entries remain",scan_directory(directory,dots,3,&empty)==0&&empty.count==2);
  CHECK("close descriptors and remove directory",close(first)==0&&close(directory)==0&&rmdir(path)==0);
  printf("%u,%u,%u,6,7,2,64,64,5\n",test,checks,errors);if(errors)return 4;
 }
 return umount(root)||rmdir(root)?5:0;
}
