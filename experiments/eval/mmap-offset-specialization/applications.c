// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sqlite3.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
static uint64_t ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(80);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int sql(sqlite3 *db,const char *query){char *error=0;int rc=sqlite3_exec(db,query,0,0,&error);if(rc){fprintf(stderr,"SQL %d %s\n",rc,error?error:"");sqlite3_free(error);}return rc;}
static int database(const char *path){
 sqlite3 *db=0;if(sqlite3_open_v2(path,&db,SQLITE_OPEN_READWRITE|SQLITE_OPEN_CREATE,"unix-none"))return 2;
 if(sql(db,"PRAGMA journal_mode=DELETE; PRAGMA synchronous=NORMAL; PRAGMA mmap_size=8388608; CREATE TABLE t(id INTEGER PRIMARY KEY,payload BLOB); BEGIN"))return 3;
 sqlite3_stmt *statement=0;if(sqlite3_prepare_v2(db,"INSERT INTO t VALUES(?1,zeroblob(128))",-1,&statement,0))return 4;
 for(unsigned i=0;i<8192;++i){if(sqlite3_bind_int(statement,1,i)||sqlite3_step(statement)!=SQLITE_DONE||sqlite3_reset(statement))return 5;}
 if(sqlite3_finalize(statement)||sql(db,"COMMIT"))return 6;
 for(unsigned i=0;i<8;++i){if(sqlite3_prepare_v2(db,"SELECT sum(id),sum(length(payload)),count(*) FROM t",-1,&statement,0))return 7;
  if(sqlite3_step(statement)!=SQLITE_ROW||sqlite3_column_int64(statement,0)!=33550336||sqlite3_column_int64(statement,1)!=1048576||sqlite3_column_int(statement,2)!=8192)return 8;
  if(sqlite3_finalize(statement))return 9;}
 if(sqlite3_prepare_v2(db,"PRAGMA integrity_check",-1,&statement,0)||sqlite3_step(statement)!=SQLITE_ROW||strcmp((const char*)sqlite3_column_text(statement,0),"ok"))return 10;
 if(sqlite3_finalize(statement)||sqlite3_close(db))return 11;puts("memory-ok");return 0;
}
static int pump(void){
 unsigned char bytes[16384];memset(bytes,37,sizeof(bytes));
 for(unsigned job=0;job<16;++job){int pipes[2];if(pipe(pipes)||fcntl(pipes[0],F_SETPIPE_SZ,65536)!=65536)return 12;
  pid_t child=fork();if(!child){close(pipes[0]);for(unsigned i=0;i<64;++i){size_t done=0;while(done<sizeof(bytes)){ssize_t n=write(pipes[1],bytes+done,sizeof(bytes)-done);if(n<=0)_exit(13);done+=n;}}close(pipes[1]);_exit(0);}
  if(child<0)return 14;close(pipes[1]);uint64_t count=0,sum=0;ssize_t n;
  while((n=read(pipes[0],bytes,sizeof(bytes)))>0){count+=n;for(ssize_t i=0;i<n;++i)sum+=bytes[i];}
  close(pipes[0]);int status=0;if(n<0||waitpid(child,&status,0)!=child||status||count!=1048576||sum!=38797312)return 15;
 }puts("pipe-ok");return 0;
}
static int cost(const char *target){
 unsigned units=10000;int pipes[2];if(pipe(pipes))return 16;uint64_t begin=ns();
 for(unsigned i=0;i<units;++i){
  if(!strcmp(target,"memory")){void *p=mmap(0,4096,3,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(p==MAP_FAILED||munmap(p,4096))return 17;}
  else if(!strcmp(target,"pipe")){if(fcntl(pipes[0],F_SETPIPE_SZ,65536)!=65536)return 18;}
  else if(prctl(PR_SET_DUMPABLE,1,0,0,0))return 19;
 }
 uint64_t end=ns();close(pipes[0]);close(pipes[1]);printf("cost,%s,%u,%llu\n",target,units,(unsigned long long)(end-begin));return 0;
}
int main(int argc,char **argv){if(argc<2)return 1;if(!strcmp(argv[1],"memory")&&argc==3)return database(argv[2]);if(!strcmp(argv[1],"pipe"))return pump();if(!strcmp(argv[1],"cost")&&argc==3)return cost(argv[2]);return 1;}
