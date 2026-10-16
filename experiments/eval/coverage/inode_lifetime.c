// SPDX-License-Identifier: GPL-2.0-only
// Normal filesystem callers, with live inode identities retained across workers.
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <semaphore.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum {FILES=2048,WORKERS=4};
struct result {uint64_t begin,end,held_begin,held_end,checks;int cpu_begin,cpu_end,error;};
struct shared {sem_t start[WORKERS],done,cleanup[WORKERS];uint64_t ino[WORKERS][FILES];struct result r[WORKERS];};
static uint64_t ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(90);return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;}
static int wait_sem(sem_t *s){int rc;do{rc=sem_wait(s);}while(rc&&errno==EINTR);return rc;}
static void value(uint64_t *p,unsigned c,unsigned w,unsigned i){for(unsigned j=0;j<8;++j)p[j]=0x137abcdef1230000ULL+c*65536+w*4096+i*8+j;}
static int read_data(int fd,unsigned c,unsigned w,unsigned i){uint64_t got[8],want[8];value(want,c,w,i);return pread(fd,got,sizeof(got),0)!=(ssize_t)sizeof(got)||memcmp(got,want,sizeof(got));}
static int sx(int dir,const char *name,int fd,uint64_t ino,unsigned links){
 struct statx s={0};int rc=fd>=0?statx(fd,"",AT_EMPTY_PATH,STATX_BASIC_STATS,&s):statx(dir,name,AT_SYMLINK_NOFOLLOW,STATX_BASIC_STATS,&s);
 return rc||!(s.stx_mask&STATX_INO)||s.stx_ino!=ino||s.stx_size!=64||s.stx_nlink!=links||!S_ISREG(s.stx_mode);
}
static void worker(struct shared *s,unsigned c,unsigned w,int dir){
 struct result *r=&s->r[w];cpu_set_t set;CPU_ZERO(&set);CPU_SET(w,&set);
 if(sched_setaffinity(0,sizeof(set),&set)||wait_sem(&s->start[w])){r->error=1;sem_post(&s->done);_exit(1);}
 r->cpu_begin=sched_getcpu();r->begin=ns();int held=-1;char a[32],b[32],d[32];
 for(unsigned i=0;i<FILES;++i){
  snprintf(a,sizeof(a),"f-%u",i);snprintf(b,sizeof(b),"h-%u",i);snprintf(d,sizeof(d),"r-%u",i);
  int fd=openat(dir,a,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);uint64_t data[8];value(data,c,w,i);struct stat st;
  if(fd<0||write(fd,data,sizeof(data))!=(ssize_t)sizeof(data)||fstat(fd,&st)||!st.st_ino){r->error=2;break;}
  s->ino[w][i]=st.st_ino;
  if(sx(dir,a,-1,st.st_ino,1)||sx(dir,0,fd,st.st_ino,1)||linkat(dir,a,dir,b,0)||sx(dir,b,-1,st.st_ino,2)||renameat(dir,a,dir,d)||sx(dir,d,-1,st.st_ino,2)||unlinkat(dir,b,0)||read_data(fd,c,w,i)){r->error=3;close(fd);break;}
  r->checks+=5;
  if(!i){held=fd;if(unlinkat(dir,d,0)||sx(dir,0,held,st.st_ino,0)){r->error=4;break;}r->held_begin=ns();++r->checks;}
  else if(close(fd)){r->error=5;break;}
  if(!(i%32)){if(read_data(held,c,w,0)){r->error=6;break;}++r->checks;}
 }
 r->end=ns();r->cpu_end=sched_getcpu();sem_post(&s->done);
 if(wait_sem(&s->cleanup[w]))_exit(7);
 if(!r->error){
  if(read_data(held,c,w,0)||sx(dir,0,held,s->ino[w][0],0))r->error=8;
  ++r->checks;r->held_end=ns();if(close(held))r->error=9;
  for(unsigned i=1;i<FILES;++i){snprintf(d,sizeof(d),"r-%u",i);int fd=openat(dir,d,O_RDONLY|O_CLOEXEC);
   if(fd<0||read_data(fd,c,w,i)||sx(dir,0,fd,s->ino[w][i],1)||close(fd)||unlinkat(dir,d,0)){r->error=10;break;}++r->checks;
  }
 }
 close(dir);_exit(r->error?1:0);
}
static int order(const void *a,const void *b){uint64_t x=*(const uint64_t *)a,y=*(const uint64_t *)b;return x<y?-1:x>y;}
int main(int argc,char **argv){
 if(argc!=2)return 2;
 char path[256],root[128],name[16];snprintf(path,sizeof(path),"%s-inodes.csv",argv[1]);FILE *out=fopen(path,"w");if(!out)return 3;
 snprintf(path,sizeof(path),"%s-inode-workers.csv",argv[1]);FILE *workers=fopen(path,"w");if(!workers)return 3;
 fputs("case,filesystem,workers,files_per_worker,begin_ns,end_ns,duration_ns,created,unique_live_inodes,data_checks,held_descriptors,unmounted,removed\n",out);
 fputs("case,filesystem,workers,worker,cpu_begin,cpu_end,begin_ns,end_ns,duration_ns,ns_per_file,held_begin_ns,held_end_ns,files,data_checks,error\n",workers);
 for(unsigned c=0;c<4;++c){
  const char *fs=c<2?"ramfs":"tmpfs";unsigned n=c%2?4:1;snprintf(root,sizeof(root),"/tmp/ev-inodes-%ld-%u",(long)getpid(),c);snprintf(name,sizeof(name),"ev-inode-%u",c);
  if(prctl(PR_SET_NAME,name,0,0,0))return 4;
  uint64_t begin=ns();if(mkdir(root,0700)||mount(fs,root,fs,MS_NOSUID|MS_NODEV,!strcmp(fs,"tmpfs")?"size=128m,nr_inodes=32768":0))return 5;
  struct statfs sf;if(statfs(root,&sf)||(unsigned long)sf.f_type!=(c<2?0x858458f6UL:0x01021994UL))return 6;
  struct shared *s=mmap(0,sizeof(*s),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(s==MAP_FAILED)return 7;memset(s,0,sizeof(*s));
  if(sem_init(&s->done,1,0))return 8;
  pid_t children[WORKERS];
  for(unsigned w=0;w<n;++w){
   if(sem_init(&s->start[w],1,0)||sem_init(&s->cleanup[w],1,0))return 8;
   snprintf(path,sizeof(path),"%s/w-%u",root,w);if(mkdir(path,0700))return 9;int dir=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC);if(dir<0)return 10;
   children[w]=fork();if(children[w]<0)return 11;if(!children[w])worker(s,c,w,dir);close(dir);
  }
  for(unsigned w=0;w<n;++w)if(sem_post(&s->start[w]))return 12;
  for(unsigned w=0;w<n;++w)if(wait_sem(&s->done))return 13;
  uint64_t live[WORKERS*FILES];unsigned count=0;
  for(unsigned w=0;w<n;++w){if(s->r[w].error)return 14;for(unsigned i=0;i<FILES;++i)live[count++]=s->ino[w][i];}
  qsort(live,count,sizeof(*live),order);for(unsigned i=0;i<count;++i)if(!live[i]||(i&&live[i]==live[i-1]))return 15;
  for(unsigned w=0;w<n;++w)if(sem_post(&s->cleanup[w]))return 16;
  uint64_t checks=0;
  for(unsigned w=0;w<n;++w){int status=0;if(waitpid(children[w],&status,0)!=children[w]||!WIFEXITED(status)||WEXITSTATUS(status))return 17;
   struct result *r=&s->r[w];if(r->cpu_begin!=(int)w||r->cpu_end!=(int)w||r->error)return 18;
   fprintf(workers,"%u,%s,%u,%u,%d,%d,%llu,%llu,%llu,%.3f,%llu,%llu,%u,%llu,%d\n",c,fs,n,w,r->cpu_begin,r->cpu_end,(unsigned long long)r->begin,(unsigned long long)r->end,(unsigned long long)(r->end-r->begin),(double)(r->end-r->begin)/FILES,(unsigned long long)r->held_begin,(unsigned long long)r->held_end,FILES,(unsigned long long)r->checks,r->error);checks+=r->checks;
   snprintf(path,sizeof(path),"%s/w-%u",root,w);if(rmdir(path))return 19;sem_destroy(&s->start[w]);sem_destroy(&s->cleanup[w]);
  }
  sem_destroy(&s->done);if(munmap(s,sizeof(*s))||umount(root)||rmdir(root))return 20;
  uint64_t end=ns();fprintf(out,"%u,%s,%u,%u,%llu,%llu,%llu,%u,%u,%llu,%u,1,1\n",c,fs,n,FILES,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),count,count,(unsigned long long)checks,n);fflush(out);fflush(workers);
 }
 if(fclose(out)||fclose(workers))return 21;
 puts("EV_INODES_OK cases=4 created=20480 unique_live=20480 workers=10 unmounted=4 data_ok=1");return 0;
}
