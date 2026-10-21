// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
struct concurrent_context;struct files_state;
static int range_prepare(struct concurrent_context*),range_before(struct concurrent_context*),range_failed(struct concurrent_context*),range_live(struct concurrent_context*),range_drained(struct concurrent_context*);
static int range_new_mm(unsigned,unsigned,struct files_state*);
#define RT_FILES_PREPARED range_prepare
#define RT_FILES_BEFORE range_before
#define RT_FILES_FAILED range_failed
#define RT_FILES_NEW_MM range_new_mm
#define RT_FILES_LIVE range_live
#define RT_FILES_DRAINED range_drained
#define RT_FILES_MAIN retained_files_main
#include "../shared-files-exec-views-20261021/reader.c"
#undef RT_FILES_MAIN
#include <linux/close_range.h>
struct range_state {int marked,closed;char environment[96];};
static struct range_state ranges;
#ifndef RT_RANGE_SEPARATED
#define RT_RANGE_SEPARATED(context) 0
#endif
#ifndef RT_RANGE_NEW_MM
#define RT_RANGE_NEW_MM(sequence,slot,state) 0
#endif
#ifndef RT_RANGE_LIVE
#define RT_RANGE_LIVE(context) 0
#endif
#ifndef RT_RANGE_DRAINED
#define RT_RANGE_DRAINED(context) 0
#endif
#define RANGE_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"close range seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int range_log(const char*phase,unsigned sequence,unsigned slot,unsigned checks,unsigned errors,struct range_state*r)
{char row[256];int n=snprintf(row,sizeof(row),"%s,%u,%u,%d,%d,%u,%u,%u,%d,%d\n",phase,sequence,slot,getpid(),getpgrp(),getuid(),checks,errors,r->marked,r->closed);return lazy_log("/output/close-range.csv",row,n,sizeof(row))||errors?1:0;}
static int range_prepare(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;ranges.marked=dup(files.keep);ranges.closed=dup(files.keep);RANGE_CHECK("create shared file table duplicates",ranges.marked>=0&&ranges.closed>=0);RANGE_CHECK("duplicates begin without exec flags",fcntl(ranges.marked,F_GETFD)==0&&fcntl(ranges.closed,F_GETFD)==0);
 snprintf(ranges.environment,sizeof(ranges.environment),"RT_CLOSE_RANGE=%d,%d",ranges.marked,ranges.closed);RANGE_CHECK("publish arguments before shared clone",putenv(ranges.environment)==0);return range_log("prepare",sequence,slot,checks,errors,&ranges);
}
static int range_before(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;
 RANGE_CHECK("separate file table and mark one descriptor",syscall(SYS_close_range,(unsigned)ranges.marked,(unsigned)ranges.marked,CLOSE_RANGE_UNSHARE|CLOSE_RANGE_CLOEXEC)==0);
 RANGE_CHECK("only selected duplicate gets an exec flag",fcntl(ranges.marked,F_GETFD)==FD_CLOEXEC&&fcntl(ranges.closed,F_GETFD)==0);RANGE_CHECK("close in separated child table",close(ranges.closed)==0);errno=0;int result=fcntl(ranges.closed,F_GETFD),saved=errno;RANGE_CHECK("child close is visible in its own table",result==-1&&saved==EBADF);
 void*map;volatile uint64_t*p=files_map(&files,ranges.marked,&map);RANGE_CHECK("marked descriptor remains usable before exec",p!=MAP_FAILED);if(p==MAP_FAILED)return 1;RANGE_CHECK("separate table keeps file data",p[0]==wanted(sequence,slot)+450000&&p[2]==wanted(sequence,slot)+451000);c->private[2]=wanted(sequence,slot)+460000;RANGE_CHECK("file-table separation retains shared memory",c->private[2]==wanted(sequence,slot)+460000);RANGE_CHECK("remove marked-descriptor view",munmap(map,4096)==0);
 int logged=range_log("separated",sequence,slot,checks,errors,&ranges);return logged?1:RT_RANGE_SEPARATED(c);
}
static int range_failed(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;RANGE_CHECK("failed exec keeps close-on-exec flag",fcntl(ranges.marked,F_GETFD)==FD_CLOEXEC);errno=0;int result=fcntl(ranges.closed,F_GETFD),saved=errno;RANGE_CHECK("failed exec keeps private close",result==-1&&saved==EBADF);RANGE_CHECK("failed exec keeps shared-memory marker",c->private[2]==wanted(sequence,slot)+460000);
 uint64_t word=0;RANGE_CHECK("marked descriptor sees post-failure mapped writes",pread(ranges.marked,&word,8,files.offset+16)==8&&word==wanted(sequence,slot)+451003);RANGE_CHECK("failed exec preserves shared file position",lseek(ranges.marked,0,SEEK_CUR)==files.offset+8);return range_log("failed",sequence,slot,checks,errors,&ranges);
}
static int range_new_mm(unsigned sequence,unsigned slot,struct files_state*f)
{
 unsigned checks=0,errors=0;struct range_state r={0};const char*arguments=getenv("RT_CLOSE_RANGE");int parsed=arguments?sscanf(arguments,"%d,%d",&r.marked,&r.closed):0;RANGE_CHECK("recover separated descriptor arguments",parsed==2&&r.marked!=r.closed);if(parsed!=2)return 1;
 errno=0;int result=fcntl(r.marked,F_GETFD),saved=errno;RANGE_CHECK("exec closes range-marked descriptor",result==-1&&saved==EBADF);errno=0;result=fcntl(r.closed,F_GETFD);saved=errno;RANGE_CHECK("exec retains earlier private close",result==-1&&saved==EBADF);
 RANGE_CHECK("reuse marked slot in new child table",dup3(f->clo,r.marked,O_CLOEXEC)==r.marked);struct stat status;RANGE_CHECK("new marked slot names child character device",fstat(r.marked,&status)==0&&S_ISCHR(status.st_mode));int holder=dup(f->keep);RANGE_CHECK("duplicate retained regular file",holder>=0);if(holder<0)return 1;
 void*map;volatile uint64_t*p=files_map(f,holder,&map);RANGE_CHECK("new child mm maps through retained file",p!=MAP_FAILED);if(p==MAP_FAILED)return 1;RANGE_CHECK("new mapping sees final shared write",p[3]==wanted(sequence,slot)+452000);RANGE_CHECK("remove new duplicate view",munmap(map,4096)==0);RANGE_CHECK("close temporary new-image duplicate",close(holder)==0);int logged=range_log("new-mm",sequence,slot,checks,errors,&r);return logged?1:RT_RANGE_NEW_MM(sequence,slot,f);
}
static int range_live(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;RANGE_CHECK("child range operation leaves parent flags unchanged",fcntl(ranges.marked,F_GETFD)==0&&fcntl(ranges.closed,F_GETFD)==0);struct stat keep,marked,closed;RANGE_CHECK("child close and slot reuse preserve parent files",fstat(files.keep,&keep)==0&&fstat(ranges.marked,&marked)==0&&fstat(ranges.closed,&closed)==0&&S_ISREG(marked.st_mode)&&S_ISREG(closed.st_mode)&&keep.st_dev==marked.st_dev&&keep.st_ino==marked.st_ino&&keep.st_dev==closed.st_dev&&keep.st_ino==closed.st_ino);RANGE_CHECK("parent sees memory shared after close_range",c->private[2]==wanted(sequence,slot)+460000);
 void*map;volatile uint64_t*p=files_map(&files,ranges.closed,&map);RANGE_CHECK("parent maps descriptor closed by child",p!=MAP_FAILED);if(p==MAP_FAILED)return 1;RANGE_CHECK("parent mapping sees both child images",p[2]==wanted(sequence,slot)+451003&&p[3]==wanted(sequence,slot)+452000);RANGE_CHECK("separated tables share open-file position",lseek(ranges.marked,0,SEEK_CUR)==files.offset+16);RANGE_CHECK("remove parent separated-table view",munmap(map,4096)==0);int logged=range_log("live",sequence,slot,checks,errors,&ranges);return logged?1:RT_RANGE_LIVE(c);
}
static int range_drained(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;RANGE_CHECK("parent duplicates survive child exit",fcntl(ranges.marked,F_GETFD)==0&&fcntl(ranges.closed,F_GETFD)==0);RANGE_CHECK("close parent separated-table duplicates",close(ranges.marked)==0&&close(ranges.closed)==0);RANGE_CHECK("remove scoped range arguments",unsetenv("RT_CLOSE_RANGE")==0);int logged=range_log("drained",sequence,slot,checks,errors,&ranges);return logged?1:RT_RANGE_DRAINED(c);
}
#undef RANGE_CHECK
static int range_init(void)
{return lazy_init_file("/output/close-range.csv",0,"phase,sequence,slot,pid,pgrp,uid,checks,errors,marked,closed\n",0620);}
#ifndef RT_RANGE_MAIN
#define RT_RANGE_MAIN __wrap_main
#endif
int RT_RANGE_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_files_main(argc,argv)||range_init();return retained_files_main(argc,argv);}
