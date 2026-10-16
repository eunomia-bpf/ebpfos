// SPDX-License-Identifier: GPL-2.0-only
// Keep one real table and address space across streaming and controlled updates.
#define main ev_fixed_record_workload_main
#include "protected_records.c"
#undef main
#include "live_records.h"

static void update_record(uint64_t *data,uint64_t *expected,uint64_t transaction) {
 for(unsigned i=0;i<32;++i){
  data[i]=data[i]*6364136223846793005ULL+transaction+i+1;
  expected[i]=expected[i]*6364136223846793005ULL+transaction+i+1;
 }
}
static struct ev_live_sample sample(unsigned phase,uint64_t seq,unsigned char *area,size_t page,
 const uint64_t *expected,uint64_t transactions,uint64_t snapshots,uint64_t begin,uint64_t end) {
 uint64_t *data=(uint64_t *)(area+2*page);
 struct ev_live_sample s={.phase=phase,.sequence=seq,.pid=(uint64_t)getpid(),.arena=(uintptr_t)area,
  .begin_ns=begin,.end_ns=end,.transactions=transactions,.snapshots=snapshots,
  .checksum=checksum(data,page/sizeof(uint64_t)),.vmas=mappings(area,5*page),.remaining=-1,
  .data_ok=equal(data,expected,page/sizeof(uint64_t))&&area[page]==17&&area[4*page-1]==43};
 return s;
}
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 int commands=atoi(argv[1]),reports=atoi(argv[2]);char path[512];
 if(snprintf(path,sizeof(path),"%s-blocks.csv",argv[3])>=(int)sizeof(path))return 2;
 FILE *blocks=fopen(path,"w");if(!blocks)return 3;
 fputs("first_transaction,last_transaction,begin_ns,end_ns,transaction_count,transaction_total_ns,maximum_ns,maximum_begin_ns,maximum_end_ns,sample_begin_ns,sample_end_ns,sample_ns\n",blocks);
 size_t page=(size_t)sysconf(_SC_PAGESIZE);if(page<256*sizeof(uint64_t))return 4;
 size_t count=page/sizeof(uint64_t);uint64_t expected[count],transactions=0,snapshots=0;
 unsigned char *area=mmap(NULL,5*page,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(area==MAP_FAILED)return 5;
 if(mprotect(area+page,3*page,PROT_READ|PROT_WRITE))return 6;
 uint64_t *data=(uint64_t *)(area+2*page);area[page]=17;area[4*page-1]=43;
 for(size_t i=0;i<count;++i)data[i]=expected[i]=0x123456789abcdef0ULL+i;
 if(mprotect(area+page,3*page,PROT_READ))return 7;
 struct ev_live_sample s=sample(EV_LR_READY,0,area,page,expected,0,0,0,now_ns());
 if(ev_lifecycle_transfer(reports,&s,sizeof(s),1))return 8;
 uint64_t open_begin=0,open_done=0,wait_begin=0;int opened=0;
 for(;;){
  struct ev_live_command command;if(ev_lifecycle_transfer(commands,&command,sizeof(command),0))return 9;
  uint64_t received=now_ns(),begin=received,end=received;
  if(command.operation==EV_LR_STREAM||command.operation==EV_LR_BATCH){
   if(opened||!command.rounds||command.rounds>1048576)return 10;
   if(command.operation==EV_LR_STREAM){s=sample(EV_LR_STREAM_BEGIN,command.sequence,area,page,expected,transactions,snapshots,begin,begin);if(ev_lifecycle_transfer(reports,&s,sizeof(s),1))return 11;}
   uint64_t block_begin=0,block_total=0,maximum=0,max_begin=0,max_end=0,first=transactions;
   begin=now_ns();
   for(uint64_t op=0;op<command.rounds;++op){
    int streaming=command.operation==EV_LR_STREAM;uint64_t start=streaming?now_ns():0;
    if(mprotect(data,page,PROT_READ|PROT_WRITE))return 12;
    update_record(data,expected,transactions);
    if(mprotect(data,page,PROT_READ))return 13;
    uint64_t stop=streaming?now_ns():0;++transactions;
    if(streaming){
     if(op%64==0){block_begin=start;block_total=0;maximum=0;first=transactions;}
     uint64_t duration=stop-start;block_total+=duration;
     if(duration>maximum){maximum=duration;max_begin=start;max_end=stop;}
     if(op%64==63||op+1==command.rounds){
      fprintf(blocks,"%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",
       (unsigned long long)first,(unsigned long long)transactions,(unsigned long long)block_begin,(unsigned long long)stop,
       (unsigned long long)(transactions-first+1),(unsigned long long)block_total,(unsigned long long)maximum,
       (unsigned long long)max_begin,(unsigned long long)max_end,(unsigned long long)start,(unsigned long long)stop,(unsigned long long)duration);
      if(!equal(data,expected,count))return 14;
     }
    }else if((op+1)%1024==0){if(snapshot(data,expected,page,count))return 15;++snapshots;}
   }
   if(fflush(blocks))return 16;
   end=now_ns();
   s=sample(command.operation==EV_LR_STREAM?EV_LR_STREAM_DONE:EV_LR_BATCH_DONE,command.sequence,area,page,expected,transactions,snapshots,begin,end);
  }else if(command.operation==EV_LR_OPEN){
   if(opened)return 17;
   open_begin=now_ns();
   if(mprotect(data,page,PROT_READ|PROT_WRITE))return 18;
   open_done=now_ns();opened=1;
   s=sample(EV_LR_OPENED,command.sequence,area,page,expected,transactions,snapshots,open_begin,open_done);
   wait_begin=now_ns();
  }else if(command.operation==EV_LR_FINISH){
   if(!opened)return 19;
   update_record(data,expected,transactions);
   if(mprotect(data,page,PROT_READ))return 20;
   end=now_ns();++transactions;opened=0;
   if(snapshot(data,expected,page,count))return 21;
   ++snapshots;
   s=sample(EV_LR_COMMITTED,command.sequence,area,page,expected,transactions,snapshots,open_begin,end);
   s.transaction_ns=end-open_begin;s.wait_ns=received-wait_begin;s.open_ns=open_done-open_begin;s.finish_ns=end-received;
  }else if(command.operation==EV_LR_STATE){
   s=sample(EV_LR_STATE_SAMPLE,command.sequence,area,page,expected,transactions,snapshots,begin,now_ns());
  }else if(command.operation==EV_LR_CLOSE){
   if(opened)return 22;
   s=sample(EV_LR_CLEANUP,command.sequence,area,page,expected,transactions,snapshots,begin,begin);
   if(munmap(area,5*page))return 23;
   s.remaining=mappings(area,5*page);s.vmas=s.remaining;s.end_ns=now_ns();
   if(s.remaining||ev_lifecycle_transfer(reports,&s,sizeof(s),1))return 24;
   return fclose(blocks)?25:0;
  }else return 26;
  if(!s.data_ok||s.vmas<1||ev_lifecycle_transfer(reports,&s,sizeof(s),1))return 27;
 }
}
