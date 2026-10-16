// SPDX-License-Identifier: GPL-2.0-only
// Use an unmodified system SQLite library through its public C API.
#define _GNU_SOURCE
#include <sqlite3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/statfs.h>
#include <sys/prctl.h>
#include <time.h>
#include "live_records.h"

enum { ROWS=1024, GROUP=256 };
struct database {
 sqlite3 *db; sqlite3_stmt *update;
 sqlite3_int64 expected[ROWS];
 uint64_t updates,commits,token;
 FILE *timings;
};
static uint64_t ns(void) {
 struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(2);
 return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;
}
static void execute(struct database *s,const char *sql) {
 char *error=NULL;int rc=sqlite3_exec(s->db,sql,NULL,NULL,&error);
 if(rc!=SQLITE_OK){fprintf(stderr,"SQLITE_EXEC rc=%d sql=%s error=%s\n",rc,sql,error?error:sqlite3_errmsg(s->db));sqlite3_free(error);exit(3);}
}
static int maps(void) {
 FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;
 char line[2048];int count=0;while(fgets(line,sizeof(line),f))++count;
 int bad=ferror(f);if(fclose(f)||bad)return -1;return count;
}
static int verify(struct database *s,uint64_t *hash) {
 sqlite3_stmt *query=NULL;int rc=sqlite3_prepare_v2(s->db,"SELECT id,value,length(payload) FROM records ORDER BY id",-1,&query,NULL);
 if(rc!=SQLITE_OK)return 0;
 unsigned count=0;int okay=1;uint64_t h=1469598103934665603ULL;
 while((rc=sqlite3_step(query))==SQLITE_ROW){
  sqlite3_int64 id=sqlite3_column_int64(query,0),value=sqlite3_column_int64(query,1);
  if(count>=ROWS||id!=count||value!=s->expected[count]||sqlite3_column_int(query,2)!=128)okay=0;
  h=(h^(uint64_t)id)*1099511628211ULL;h=(h^(uint64_t)value)*1099511628211ULL;++count;
 }
 if(rc!=SQLITE_DONE||count!=ROWS)okay=0;
 if(sqlite3_finalize(query)!=SQLITE_OK)okay=0;*hash=h;return okay;
}
static int integrity(struct database *s) {
 sqlite3_stmt *query=NULL;int okay=0;
 if(sqlite3_prepare_v2(s->db,"PRAGMA integrity_check",-1,&query,NULL)!=SQLITE_OK)return 0;
 if(sqlite3_step(query)==SQLITE_ROW){const unsigned char *v=sqlite3_column_text(query,0);okay=v&&!strcmp((const char *)v,"ok");}
 if(sqlite3_finalize(query)!=SQLITE_OK)okay=0;return okay;
}
static void update(struct database *s,int advance) {
 unsigned id=(s->updates*17)%ROWS;sqlite3_int64 delta=s->updates%7+1;
 if(sqlite3_bind_int64(s->update,1,delta)!=SQLITE_OK||sqlite3_bind_int(s->update,2,id)!=SQLITE_OK||sqlite3_step(s->update)!=SQLITE_DONE||sqlite3_changes(s->db)!=1||sqlite3_reset(s->update)!=SQLITE_OK)exit(4);
 s->expected[id]+=delta;if(advance)++s->updates;
}
static void commit(struct database *s,const char *phase,uint64_t sequence,uint64_t first,uint64_t begin) {
 execute(s,"COMMIT");++s->commits;uint64_t end=ns();
 fprintf(s->timings,"%s,%llu,%llu,%llu,%llu,%llu,%llu\n",phase,(unsigned long long)sequence,(unsigned long long)first,(unsigned long long)s->updates,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin));
}
static struct ev_live_sample sample(struct database *s,unsigned phase,uint64_t sequence,uint64_t begin,uint64_t end) {
 // Reuse the existing evaluation wire layout, not its record/COW semantics:
 // transactions=SQL row updates, arena=connection identity, snapshots=zero,
 // vmas=whole-process mappings, remaining=database files after cleanup.
 struct ev_live_sample out={.phase=phase,.sequence=sequence,.pid=getpid(),.arena=s->token,
  .begin_ns=begin,.end_ns=end,.transactions=s->updates,.snapshots=0,.vmas=maps(),.remaining=-1};
 out.data_ok=verify(s,&out.checksum);return out;
}
static void method(struct database *s,const char *prefix,const char *database_path) {
 char path[512];snprintf(path,sizeof(path),"%s-sqlite-method.csv",prefix);FILE *out=fopen(path,"w");if(!out)exit(5);
 struct statfs fs;if(statfs(database_path,&fs))exit(5);
 fprintf(out,"version,source_id,rows,rows_per_sql_transaction,filesystem_magic,vfs,journal_mode,synchronous,mmap_size\n%s,%s,%d,%d,%lx,unix-none,",sqlite3_libversion(),sqlite3_sourceid(),ROWS,GROUP,(unsigned long)fs.f_type);
 const char *pragmas[]={"PRAGMA journal_mode","PRAGMA synchronous","PRAGMA mmap_size"};
 for(unsigned i=0;i<3;++i){sqlite3_stmt *q=NULL;
  if(sqlite3_prepare_v2(s->db,pragmas[i],-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)exit(5);
  fprintf(out,"%s%s",i?",":"",sqlite3_column_text(q,0));if(sqlite3_finalize(q)!=SQLITE_OK)exit(5);
 }fputc('\n',out);if(fclose(out))exit(5);
}
int main(int argc,char **argv) {
 if(argc!=4||prctl(PR_SET_NAME,"ev-sqlite",0,0,0))return 2;int commands=atoi(argv[1]),reports=atoi(argv[2]);const char *path="/tmp/ev-sqlite.db";char output[512];
 struct database state={0},*s=&state;
 snprintf(output,sizeof(output),"%s-sqlite-transactions.csv",argv[3]);s->timings=fopen(output,"w");if(!s->timings)return 6;
 fputs("phase,sequence,first_update,last_update,begin_ns,end_ns,duration_ns\n",s->timings);
 // This retained kernel lacks FILE_LOCKING. The ordinary VFS/WAL attempt is
 // retained separately; this control owns one private connection at a time.
 if(sqlite3_open_v2(path,&s->db,SQLITE_OPEN_READWRITE|SQLITE_OPEN_CREATE,"unix-none")!=SQLITE_OK)return 7;s->token=(uintptr_t)s->db;
 execute(s,"PRAGMA journal_mode=DELETE; PRAGMA synchronous=NORMAL; PRAGMA temp_store=MEMORY; PRAGMA cache_size=-2048; PRAGMA mmap_size=8388608;");
 execute(s,"CREATE TABLE records(id INTEGER PRIMARY KEY,value INTEGER NOT NULL,payload BLOB NOT NULL); BEGIN IMMEDIATE;");
 sqlite3_stmt *insert=NULL;if(sqlite3_prepare_v2(s->db,"INSERT INTO records VALUES(?1,?2,zeroblob(128))",-1,&insert,NULL)!=SQLITE_OK)return 8;
 for(unsigned i=0;i<ROWS;++i){s->expected[i]=i;
  if(sqlite3_bind_int(insert,1,i)!=SQLITE_OK||sqlite3_bind_int64(insert,2,i)!=SQLITE_OK||sqlite3_step(insert)!=SQLITE_DONE||sqlite3_reset(insert)!=SQLITE_OK)return 8;
 }if(sqlite3_finalize(insert)!=SQLITE_OK)return 8;execute(s,"COMMIT");
 if(sqlite3_prepare_v2(s->db,"UPDATE records SET value=value+?1 WHERE id=?2",-1,&s->update,NULL)!=SQLITE_OK)return 9;
 method(s,argv[3],path);struct ev_live_sample out=sample(s,EV_LR_READY,0,0,ns());
 if(!out.data_ok||ev_lifecycle_transfer(reports,&out,sizeof(out),1))return 10;
 int opened=0;uint64_t open_begin=0,open_done=0,wait_begin=0;
 for(;;){struct ev_live_command command;if(ev_lifecycle_transfer(commands,&command,sizeof(command),0))return 11;
  uint64_t received=ns(),begin=received,end=received;
  if(command.operation==EV_LR_STREAM||command.operation==EV_LR_BATCH){
   if(opened||!command.rounds||command.rounds>1048576)return 12;
   if(command.operation==EV_LR_STREAM){out=sample(s,EV_LR_STREAM_BEGIN,command.sequence,begin,begin);if(ev_lifecycle_transfer(reports,&out,sizeof(out),1))return 13;}
   begin=ns();uint64_t done=0;
   while(done<command.rounds){uint64_t tx_begin=ns(),first=s->updates+1;execute(s,"BEGIN IMMEDIATE");
    unsigned count=0;while(count<GROUP&&done<command.rounds){update(s,1);++count;++done;}
    commit(s,command.operation==EV_LR_STREAM?"stream":"batch",command.sequence,first,tx_begin);
   }end=ns();if(fflush(s->timings))return 14;
   out=sample(s,command.operation==EV_LR_STREAM?EV_LR_STREAM_DONE:EV_LR_BATCH_DONE,command.sequence,begin,end);
  }else if(command.operation==EV_LR_OPEN){
   if(opened)return 15;open_begin=ns();execute(s,"BEGIN IMMEDIATE");update(s,0);open_done=ns();opened=1;
   out=sample(s,EV_LR_OPENED,command.sequence,open_begin,open_done);wait_begin=ns();
  }else if(command.operation==EV_LR_FINISH){
   if(!opened)return 16;++s->updates;commit(s,"held",command.sequence,s->updates,open_begin);end=ns();opened=0;
   out=sample(s,EV_LR_COMMITTED,command.sequence,open_begin,end);
   out.transaction_ns=end-open_begin;out.wait_ns=received-wait_begin;out.open_ns=open_done-open_begin;out.finish_ns=end-received;
  }else if(command.operation==EV_LR_STATE){out=sample(s,EV_LR_STATE_SAMPLE,command.sequence,begin,ns());
  }else if(command.operation==EV_LR_CLOSE){
   if(opened)return 17;out=sample(s,EV_LR_CLEANUP,command.sequence,begin,begin);
   int valid=out.data_ok&&integrity(s);if(sqlite3_finalize(s->update)!=SQLITE_OK||sqlite3_close(s->db)!=SQLITE_OK)return 18;
   s->db=NULL;if(sqlite3_open_v2(path,&s->db,SQLITE_OPEN_READONLY,"unix-none")!=SQLITE_OK)return 19;
   uint64_t hash=0;valid=valid&&verify(s,&hash)&&hash==out.checksum&&integrity(s);
   if(sqlite3_close(s->db)!=SQLITE_OK)return 20;s->db=NULL;
   const char *files[]={"/tmp/ev-sqlite.db","/tmp/ev-sqlite.db-wal","/tmp/ev-sqlite.db-shm","/tmp/ev-sqlite.db-journal"};
   for(unsigned i=0;i<4;++i)if(unlink(files[i])&&errno!=ENOENT)return 21;
   out.remaining=0;for(unsigned i=0;i<4;++i)out.remaining+=!access(files[i],F_OK);
   out.data_ok=valid;out.vmas=maps();out.end_ns=ns();
   snprintf(output,sizeof(output),"%s-sqlite-final.csv",argv[3]);FILE *final=fopen(output,"w");if(!final)return 22;
   fprintf(final,"row_updates,sql_transactions,integrity_and_reopen_ok,remaining_files,checksum\n%llu,%llu,%d,%lld,%llu\n",(unsigned long long)s->updates,(unsigned long long)s->commits,valid,(long long)out.remaining,(unsigned long long)out.checksum);
   if(fclose(final)||fflush(s->timings)||fclose(s->timings)||ev_lifecycle_transfer(reports,&out,sizeof(out),1))return 23;
   return valid&&!out.remaining?0:24;
  }else return 25;
  if(!out.data_ok||out.vmas<1||ev_lifecycle_transfer(reports,&out,sizeof(out),1))return 26;
 }
}
