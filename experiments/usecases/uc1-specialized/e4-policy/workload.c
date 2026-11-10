/* Experiment controller only. The shared publisher owns selection/retirement. */
#define _GNU_SOURCE
#include <sys/types.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <sys/mount.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static uint64_t clock_ns(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void join(const char *group){char path[128];snprintf(path,sizeof(path),"/sys/fs/cgroup/%s/cgroup.procs",group);int f=open(path,O_WRONLY);if(f<0){perror(path);exit(2);}if(write(f,"0",1)!=1){perror("join");exit(2);}close(f);}
static pid_t publish(int rep,int *release){int ready[2],stop[2];pipe(ready);pipe(stop);pid_t p=fork();if(!p){close(ready[0]);close(stop[1]);char a[32],b[32],record[128],log[128];snprintf(a,sizeof(a),"%d",ready[1]);snprintf(b,sizeof(b),"%d",stop[0]);snprintf(record,sizeof(record),"/output/publish-%d.json",rep);snprintf(log,sizeof(log),"/output/publish-%d.log",rep);int f=open(log,O_WRONLY|O_CREAT|O_TRUNC,0644);dup2(f,1);dup2(f,2);close(f);execl("/image-link","image-link","--result",record,"--cgroup","/sys/fs/cgroup/a","/candidate/image.tsv","--","/controller","hold",a,b,NULL);_exit(125);}close(ready[1]);close(stop[0]);char c;ssize_t n=read(ready[0],&c,1);close(ready[0]);if(n!=1){int status;waitpid(p,&status,0);close(stop[1]);return -1;}*release=stop[1];return p;}
struct counters{unsigned long long ios,sectors,inflight;};
static struct counters stats(const char *dev){char path[128],line[512];snprintf(path,sizeof(path),"/sys/block/%s/stat",dev);FILE *f=fopen(path,"r");if(!f){perror(path);exit(2);}fgets(line,sizeof(line),f);fclose(f);unsigned long long v[17]={};char *s=line;for(unsigned i=0;i<17;i++)v[i]=strtoull(s,&s,10);return (struct counters){v[0],v[2],v[8]};}
static pid_t fio(const char *tenant,const char *mode,int rep){pid_t p=fork();if(!p){join(tenant);char output[128],name[64],path[128];snprintf(output,sizeof(output),"--output=/output/fio-%d-%s-%s.json",rep,mode,tenant);snprintf(name,sizeof(name),"--name=%s",tenant);snprintf(path,sizeof(path),"--filename=/data-%s/payload",tenant);const char *rw=!strcmp(tenant,"b")?"--rw=randread":"--rw=read:60k";execl("/fio","fio",name,path,rw,"--readonly","--ioengine=sync","--direct=0","--bs=4k","--size=256m","--io_size=16m","--randrepeat=1","--randseed=20261105","--fadvise_hint=0","--invalidate=1","--output-format=json",output,NULL);perror("fio");_exit(126);}return p;}
int main(int argc,char **argv){if(argc==4&&!strcmp(argv[1],"hold")){char c='r';write(atoi(argv[2]),&c,1);close(atoi(argv[2]));read(atoi(argv[3]),&c,1);return 0;}
 int result=0;int support=argc>1&&!strcmp(argv[1],"support");int repetitions=argc>2?atoi(argv[2]):5;
 unsigned initial_ra=0;FILE *queue=fopen("/sys/block/vda/queue/read_ahead_kb","r");fscanf(queue,"%u",&initial_ra);fclose(queue);
 FILE *out=fopen("/output/device.csv","w");fputs("rep,mode,tenant,elapsed_ns,read_ios,read_sectors,exit_status\n",out);
 for(int offset=0;offset<repetitions;offset++)for(int step=0;step<(support?3:2);step++){int rep=offset+(argc>3?atoi(argv[3]):0);
  int arm=(rep+step)%(support?3:2);const char *mode=arm==0?"default":arm==1?"ra0":"scoped";
  queue=fopen("/sys/block/vda/queue/read_ahead_kb","w");fprintf(queue,"%u\n",arm==1?0:initial_ra);fclose(queue);
  int release=-1;pid_t owner=-1;if(arm==2){owner=publish(rep,&release);if(owner<0){fclose(out);return 3;}}
  sync();
  if(umount("/data-a")||umount("/data-b")){perror("unmount data");return 2;}
  if(mount("/dev/vda","/data-a","ext4",MS_RDONLY,NULL)||mount("/dev/vdb","/data-b","ext4",MS_RDONLY,NULL)){perror("remount data");return 2;}
  fprintf(stderr,"cache-reset rep=%d mode=%s readonly-remount=ok\n",rep,mode);
  struct counters before[2]={stats("vda"),stats("vdb")};uint64_t start=clock_ns();pid_t children[2]={fio("a",mode,rep),fio("b",mode,rep)};
  fprintf(stderr,"cell rep=%d mode=%s a_pid=%d b_pid=%d\n",rep,mode,children[0],children[1]);
  int status[2];uint64_t elapsed[2]={};int remaining=2;while(remaining){for(unsigned i=0;i<2;i++)if(!elapsed[i]&&waitpid(children[i],&status[i],WNOHANG)==children[i]){elapsed[i]=clock_ns()-start;remaining--;}if(remaining)usleep(100);}
  for(unsigned i=0;i<2;i++)if(status[i])result=1;
  while(stats("vda").inflight||stats("vdb").inflight)usleep(1000);
  struct counters after[2]={stats("vda"),stats("vdb")};
  for(unsigned i=0;i<2;i++)fprintf(out,"%d,%s,%c,%llu,%llu,%llu,%d\n",rep,mode,'a'+i,(unsigned long long)elapsed[i],after[i].ios-before[i].ios,after[i].sectors-before[i].sectors,status[i]);fflush(out);
  if(owner>0){write(release,"q",1);close(release);int st;waitpid(owner,&st,0);if(st)result=1;fprintf(stderr,"restore rep=%d status=%d\n",rep,st);}
 }
 queue=fopen("/sys/block/vda/queue/read_ahead_kb","w");fprintf(queue,"%u\n",initial_ra);fclose(queue);
 fclose(out);return result;
}
