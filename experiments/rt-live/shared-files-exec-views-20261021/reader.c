// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
struct concurrent_context;
static int files_prepare(struct concurrent_context*),files_before(struct concurrent_context*),files_failed(struct concurrent_context*),files_live(struct concurrent_context*),files_drained(struct concurrent_context*);
static int files_new_mm(unsigned,unsigned);
#define RT_CONCURRENT_PREPARE files_prepare
#define RT_CONCURRENT_CLONE_FLAGS (CLONE_VM|CLONE_FILES|SIGCHLD)
#define RT_CONCURRENT_NEW_MM files_new_mm
#define RT_CONCURRENT_PARENT_LIVE files_live
#define RT_FAILED_EXEC_BEFORE files_before
#define RT_FAILED_EXEC_AFTER files_failed
#define RT_FAILED_PARENT_AFTER files_drained
#define RT_FAILED_MAIN retained_failed_main
#include "../failed-shared-mm-exec-views-20261021/reader.c"
#undef RT_FAILED_MAIN
#include <sys/stat.h>
struct files_state {int keep,clo,alias,closed;long offset;char environment[128];};
static struct files_state files;
#ifndef RT_FILES_PREPARED
#define RT_FILES_PREPARED(context) 0
#endif
#ifndef RT_FILES_BEFORE
#define RT_FILES_BEFORE(context) 0
#endif
#ifndef RT_FILES_FAILED
#define RT_FILES_FAILED(context) 0
#endif
#ifndef RT_FILES_NEW_MM
#define RT_FILES_NEW_MM(sequence,slot,state) 0
#endif
#ifndef RT_FILES_LIVE
#define RT_FILES_LIVE(context) 0
#endif
#ifndef RT_FILES_DRAINED
#define RT_FILES_DRAINED(context) 0
#endif
#define FILE_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"shared files seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int files_log(const char*phase,unsigned sequence,unsigned slot,unsigned checks,unsigned errors,struct files_state*f)
{char row[320];int n=snprintf(row,sizeof(row),"%s,%u,%u,%d,%d,%u,%u,%u,%d,%d,%d,%d,%ld\n",phase,sequence,slot,getpid(),getpgrp(),getuid(),checks,errors,f->keep,f->clo,f->alias,f->closed,f->offset);return lazy_log("/output/shared-files.csv",row,n,sizeof(row))||errors?1:0;}
static volatile uint64_t*files_map(struct files_state*f,int fd,void**mapping)
{long page=f->offset&~4095L;*mapping=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,page);return *mapping==MAP_FAILED?MAP_FAILED:(volatile uint64_t*)((char*)*mapping+(f->offset-page));}
static int files_prepare(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;files.offset=(sequence*2+slot)*32L;
 files.keep=open("/shared-fd-state",O_RDWR);FILE_CHECK("open shared file description",files.keep>=0);if(files.keep<0)return 1;
 uint64_t words[4];for(unsigned i=0;i<4;i++)words[i]=wanted(sequence,slot)+450000+i;FILE_CHECK("initialize owned record",pwrite(files.keep,words,sizeof(words),files.offset)==sizeof(words));
 files.clo=fcntl(files.keep,F_DUPFD_CLOEXEC,0);files.alias=dup(files.keep);files.closed=dup(files.keep);FILE_CHECK("duplicate shared descriptors",files.clo>=0&&files.alias>=0&&files.closed>=0);
 FILE_CHECK("only selected duplicate closes on exec",fcntl(files.keep,F_GETFD)==0&&fcntl(files.clo,F_GETFD)==FD_CLOEXEC&&fcntl(files.alias,F_GETFD)==0&&fcntl(files.closed,F_GETFD)==0);
 FILE_CHECK("initialize shared file offset",lseek(files.keep,files.offset,SEEK_SET)==files.offset);
 snprintf(files.environment,sizeof(files.environment),"RT_SHARED_FILES=%d,%d,%d,%d,%ld",files.keep,files.clo,files.alias,files.closed,files.offset);FILE_CHECK("publish descriptor arguments before clone",putenv(files.environment)==0);
 int logged=files_log("prepare",sequence,slot,checks,errors,&files);return logged?1:RT_FILES_PREPARED(c);
}
static int files_before(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;uint64_t value=0;
 FILE_CHECK("child reads shared file position",read(files.keep,&value,8)==8&&value==wanted(sequence,slot)+450000);FILE_CHECK("duplicate observes shared offset",lseek(files.alias,0,SEEK_CUR)==files.offset+8);
 FILE_CHECK("close descriptor in shared table",close(files.closed)==0);errno=0;int result=fcntl(files.closed,F_GETFD),saved=errno;FILE_CHECK("closed shared slot is absent",result==-1&&saved==EBADF);
 void*map;volatile uint64_t*p=files_map(&files,files.keep,&map);FILE_CHECK("map through shared descriptor table",p!=MAP_FAILED);if(p==MAP_FAILED)return 1;
 FILE_CHECK("shared file starts with expected words",p[0]==wanted(sequence,slot)+450000&&p[1]==wanted(sequence,slot)+450001);p[2]=wanted(sequence,slot)+451000;FILE_CHECK("publish file-backed shared write",p[2]==wanted(sequence,slot)+451000);FILE_CHECK("remove shared-table mapping",munmap(map,4096)==0);
 int logged=files_log("before",sequence,slot,checks,errors,&files);return logged?1:RT_FILES_BEFORE(c);
}
static int files_failed(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;
 FILE_CHECK("failed exec preserves descriptor flags",fcntl(files.keep,F_GETFD)==0&&fcntl(files.clo,F_GETFD)==FD_CLOEXEC&&fcntl(files.alias,F_GETFD)==0);errno=0;int result=fcntl(files.closed,F_GETFD),saved=errno;FILE_CHECK("failed exec keeps shared close",result==-1&&saved==EBADF);
 FILE_CHECK("failed exec preserves file position",lseek(files.alias,0,SEEK_CUR)==files.offset+8);
 void*map;volatile uint64_t*p=files_map(&files,files.alias,&map);FILE_CHECK("map after failed exec through duplicate",p!=MAP_FAILED);if(p==MAP_FAILED)return 1;FILE_CHECK("failed exec preserves mapped write",p[2]==wanted(sequence,slot)+451000);p[2]=wanted(sequence,slot)+451003;FILE_CHECK("publish after all failed attempts",p[2]==wanted(sequence,slot)+451003);FILE_CHECK("remove failed-exec mapping",munmap(map,4096)==0);
 int logged=files_log("failed",sequence,slot,checks,errors,&files);return logged?1:RT_FILES_FAILED(c);
}
static int files_new_mm(unsigned sequence,unsigned slot)
{
 unsigned checks=0,errors=0;struct files_state f={0};const char*arguments=getenv("RT_SHARED_FILES");int parsed=arguments?sscanf(arguments,"%d,%d,%d,%d,%ld",&f.keep,&f.clo,&f.alias,&f.closed,&f.offset):0;FILE_CHECK("recover inherited descriptor arguments",parsed==5&&f.offset==(sequence*2+slot)*32L);if(parsed!=5)return 1;
 errno=0;int result=fcntl(f.clo,F_GETFD),saved=errno;FILE_CHECK("exec closes selected duplicate",result==-1&&saved==EBADF);errno=0;result=fcntl(f.closed,F_GETFD);saved=errno;FILE_CHECK("exec retains earlier shared close",result==-1&&saved==EBADF);
 FILE_CHECK("exec preserves unflagged descriptors",fcntl(f.keep,F_GETFD)==0&&fcntl(f.alias,F_GETFD)==0);FILE_CHECK("exec preserves shared file position",lseek(f.alias,0,SEEK_CUR)==f.offset+8);uint64_t value=0;FILE_CHECK("new image reads next shared word",read(f.keep,&value,8)==8&&value==wanted(sequence,slot)+450001);FILE_CHECK("new image advances original file description",lseek(f.alias,0,SEEK_CUR)==f.offset+16);
 void*map;volatile uint64_t*p=files_map(&f,f.keep,&map);FILE_CHECK("map file from new address space",p!=MAP_FAILED);if(p==MAP_FAILED)return 1;FILE_CHECK("new image observes failed-exec writes",p[2]==wanted(sequence,slot)+451003&&p[3]==wanted(sequence,slot)+450003);p[3]=wanted(sequence,slot)+452000;FILE_CHECK("new image publishes through retained file",p[3]==wanted(sequence,slot)+452000);FILE_CHECK("remove new-image file view",munmap(map,4096)==0);
 FILE_CHECK("new image closes its private table alias",close(f.alias)==0);int replacement=open("/dev/null",O_WRONLY|O_CLOEXEC);int installed=replacement;if(replacement>=0&&replacement!=f.clo){installed=dup3(replacement,f.clo,O_CLOEXEC);if(close(replacement))installed=-1;}FILE_CHECK("replace old close-on-exec slot privately",installed==f.clo);
 struct stat status;FILE_CHECK("replacement slot names a character device",fstat(f.clo,&status)==0&&S_ISCHR(status.st_mode));FILE_CHECK("write private replacement descriptor",write(f.clo,"x",1)==1);
 // Keep the replacement live until the existing parent/child barriers finish.
 int logged=files_log("new-mm",sequence,slot,checks,errors,&f);return logged?1:RT_FILES_NEW_MM(sequence,slot,&f);
}
static int files_live(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;errno=0;int result=fcntl(files.closed,F_GETFD),saved=errno;FILE_CHECK("parent observes pre-exec shared close",result==-1&&saved==EBADF);
 FILE_CHECK("parent keeps descriptors closed in child",fcntl(files.keep,F_GETFD)==0&&fcntl(files.clo,F_GETFD)==FD_CLOEXEC&&fcntl(files.alias,F_GETFD)==0);struct stat keep,clo;FILE_CHECK("parent slot still names original regular file",fstat(files.keep,&keep)==0&&fstat(files.clo,&clo)==0&&S_ISREG(clo.st_mode)&&keep.st_dev==clo.st_dev&&keep.st_ino==clo.st_ino);
 FILE_CHECK("shared file position survives table separation",lseek(files.keep,0,SEEK_CUR)==files.offset+16);void*map;volatile uint64_t*p=files_map(&files,files.clo,&map);FILE_CHECK("parent maps while child replacement is live",p!=MAP_FAILED);if(p==MAP_FAILED)return 1;
 FILE_CHECK("parent reads both images through original slot",p[0]==wanted(sequence,slot)+450000&&p[1]==wanted(sequence,slot)+450001&&p[2]==wanted(sequence,slot)+451003&&p[3]==wanted(sequence,slot)+452000);FILE_CHECK("parent removes live file view",munmap(map,4096)==0);
 int logged=files_log("live",sequence,slot,checks,errors,&files);return logged?1:RT_FILES_LIVE(c);
}
static int files_drained(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;FILE_CHECK("parent close-on-exec descriptor survives child exit",fcntl(files.clo,F_GETFD)==FD_CLOEXEC);FILE_CHECK("parent alias keeps shared final offset",lseek(files.alias,0,SEEK_CUR)==files.offset+16);uint64_t words[4];FILE_CHECK("parent reads final file record",pread(files.keep,words,sizeof(words),files.offset)==sizeof(words)&&words[0]==wanted(sequence,slot)+450000&&words[1]==wanted(sequence,slot)+450001&&words[2]==wanted(sequence,slot)+451003&&words[3]==wanted(sequence,slot)+452000);
 FILE_CHECK("parent closes retained table entries",close(files.keep)==0&&close(files.clo)==0&&close(files.alias)==0);FILE_CHECK("remove scoped descriptor arguments",unsetenv("RT_SHARED_FILES")==0);int logged=files_log("drained",sequence,slot,checks,errors,&files);return logged?1:RT_FILES_DRAINED(c);
}
#undef FILE_CHECK
static int files_init(void)
{return lazy_init_file("/shared-fd-state",16384,0,0660)||lazy_init_file("/output/shared-files.csv",0,"phase,sequence,slot,pid,pgrp,uid,checks,errors,keep,clo,alias,closed,offset\n",0620);}
static int files_audit(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;int fd=open("/shared-fd-state",O_RDONLY|O_CLOEXEC);if(fd<0)return 1;
 for(unsigned i=0;i<170;i++)for(unsigned s=0;s<2;s++){uint64_t values[4];if(pread(fd,values,sizeof(values),(i*2+s)*32L)!=sizeof(values))return 1;unsigned offsets[]={450000,450001,451003,452000};for(unsigned j=0;j<4;j++)errors+=values[j]!=(i<count?wanted(i,s)+offsets[j]:0);}
 if(close(fd))return 1;printf("windows,participants,records,errors\n%u,2,%u,%d\n",count,count*2,errors);return errors?1:0;
}
#ifndef RT_FILES_MAIN
#define RT_FILES_MAIN __wrap_main
#endif
int RT_FILES_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_failed_main(argc,argv)||files_init();if(argc==2&&!strcmp(argv[1],"--shared-files-audit"))return files_audit();return retained_failed_main(argc,argv);}
