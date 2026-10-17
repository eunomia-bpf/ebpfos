// SPDX-License-Identifier: GPL-2.0-only
// Private configured XArray layouts: original saved LLVM versus its real cuts.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <vector>
#include <limits>
using U=uint64_t;
struct Cursor { void *xa; U index; uint8_t shift,sibs,offset,pad; void *node,*alloc,*update,*lru; };
struct Node { uint8_t shift,offset,count,values; uint32_t pad; Node *parent; void *array; U list[2]; void *slots[64]; U marks[3]; };
struct Array { uint32_t lock,flags; void *head; };
static_assert(sizeof(Cursor)==56 && offsetof(Cursor,node)==24);
static_assert(sizeof(Node)==576 && offsetof(Node,slots)==40 && offsetof(Node,marks)==552);
static_assert(sizeof(Array)==16 && offsetof(Array,head)==8);
extern "C" void *saved_xarray_original(Cursor*,U,uint32_t);
extern "C" U saved_xarray_1(Cursor*,U*);
extern "C" U saved_xarray_4(Cursor*,U*);
extern "C" U saved_xarray_16(Cursor*,U*);
struct Read { U address,value,width; bool operator==(const Read &r)const{return address==r.address&&value==r.value&&width==r.width;} };
static std::vector<Read> reads;
static Cursor *observedCursor;
static U address(void *p){auto n=reinterpret_cast<U>(p),base=reinterpret_cast<U>(observedCursor);return n>=base&&n<base+sizeof(Cursor)?0x1000+n-base:n;}
extern "C" void proto_before_read(void*,U){}
extern "C" void proto_read(void *p,U value,U width){reads.push_back({address(p),value,width});}
extern "C" void proto_store(void *p,U value,U width){reads.push_back({address(p),value,width|0x10000});}
static U bits(void *p){return reinterpret_cast<U>(p);}
static void *ptr(U n){return reinterpret_cast<void*>(n);}
static bool isnode(void *p){return (bits(p)&3)==2 && bits(p)>4096;}
static U value(U n){return (n<<1)|1;}
struct Fixture {
 Array xa{};std::vector<std::unique_ptr<Node>> nodes;
 Node *make(unsigned shift,unsigned offset,Node *parent){nodes.push_back(std::make_unique<Node>());auto *n=nodes.back().get();n->shift=shift;n->offset=offset;n->parent=parent;n->array=&xa;return n;}
 Fixture(unsigned shape) {
  if(shape==0)return;
  if(shape==1){xa.head=ptr(value(101));xa.flags=0x06000000;return;}
  if(shape==2){xa.head=ptr(value(101));return;}
  bool track=shape==7;xa.flags=track?4:0;
  auto *root=make(shape>=5?6:0,0,nullptr);xa.head=ptr(bits(root)+2);
  for(unsigned child:shape>=5?std::vector<unsigned>{0,1,63}:std::vector<unsigned>{0}) {
   auto *leaf=root;
   if(shape>=5){leaf=make(0,child,root);root->slots[child]=ptr(bits(leaf)+2);root->count++;}
   for(unsigned off=0;off<64;off++) {
    bool present=shape==3?off==0:shape==4?true:shape==6?off==0||off==63:off==1||off==7||off==31||off==63;
    if(present){leaf->slots[off]=ptr(value(1000+child*64+off));leaf->count++;leaf->values++;}
    if(track?!present:present)leaf->marks[0]|=U(1)<<off;
    if(present&&off%2)leaf->marks[1]|=U(1)<<off;
    if(present&&off%3==0)leaf->marks[2]|=U(1)<<off;
   }
   if(shape>=5)for(unsigned mark=0;mark<3;mark++)if(leaf->marks[mark])root->marks[mark]|=U(1)<<child;
  }
  if(track&&shape>=5)root->marks[0]=~U(0);
  for(unsigned mark=0;mark<3;mark++)if(root->marks[mark])xa.flags|=33554432U<<mark;
 }
 Cursor start(U index,bool positioned){Cursor c{};c.xa=&xa;c.index=index;c.node=ptr(3);
  if(positioned){void *entry=xa.head;Node *node=nullptr;
   if((!isnode(entry)&&index!=0)||(isnode(entry)&& (index>>static_cast<Node*>(ptr(bits(entry)-2))->shift)>63)){c.node=ptr(1);return c;}
   while(isnode(entry)){node=static_cast<Node*>(ptr(bits(entry)-2));unsigned off=(index>>node->shift)&63;c.offset=off;entry=node->slots[off];}c.node=node;}
  return c;
 }
};
// Source-style reference for the configured no-multi-index layouts in this test.
// It follows canonical xas_find_marked's observable result and cursor stores.
static void *reference(Cursor *s,U maximum,unsigned mark){
 bool advance=true;void *entry=nullptr;
 auto bounds=[&](){s->node=ptr(s->index>maximum?3:1);return static_cast<void*>(nullptr);};
 auto move=[&](unsigned off){auto *n=static_cast<Node*>(s->node);s->index=(s->index&(U(-64)<<n->shift))+(U(off)<<n->shift);};
 if(s->index>maximum){s->node=ptr(3);return nullptr;}
 if(!s->node){s->index=1;return bounds();}
 if(bits(s->node)<=3){advance=false;auto *xa=static_cast<Array*>(s->xa);entry=xa->head;s->node=nullptr;
  U maximumIndex=isnode(entry)?(U(64)<<static_cast<Node*>(ptr(bits(entry)-2))->shift)-1:0;
  if(s->index>maximumIndex)return bounds();
  if(!isnode(entry)){if(xa->flags&(33554432U<<mark))return entry;s->index=1;return bounds();}
  s->node=ptr(bits(entry)-2);s->offset=s->index>>static_cast<Node*>(s->node)->shift;
 }
 for(unsigned watchdog=0;watchdog<10000 && s->index<=maximum;watchdog++){
  auto *n=static_cast<Node*>(s->node);
  if(s->offset==64){s->offset=n->offset+1;s->node=n->parent;if(!s->node)break;advance=false;continue;}
  unsigned from=s->offset+advance;U marked=from<64?n->marks[mark]&(U(-1)<<from):0;
  unsigned off=marked?__builtin_ctzll(marked):64;
  if(off>s->offset){advance=false;move(off);if(s->index-1>=maximum){s->node=ptr(3);return nullptr;}s->offset=off;if(off==64)continue;}
  entry=n->slots[s->offset];if(!entry && !(static_cast<Array*>(s->xa)->flags&4 && mark==0))continue;
  if(!isnode(entry))return entry;s->node=ptr(bits(entry)-2);s->offset=(s->index>>static_cast<Node*>(s->node)->shift)&63;
 }
 return bounds();
}
struct Guarded { U before=0x11223344;std::array<U,STATE_SLOTS> state{};U after=0x55667788; };
static bool same(const Cursor &a,const Cursor &b){return std::memcmp(&a,&b,sizeof(a))==0;}
int main(){
 std::printf("shape,mark,start,max_mode,positioned,quantum,answer,index,node_kind,correct,reference_equal,trace_equal,pending,calls,source_reads,relocation_errors,done_stable,invalid_stable,canary_ok,wrong_diff,wrong_complete,null_checked\n");
 unsigned errors=0,cases=0;U allpending=0;const U starts[]={0,1,7,31,63,64,65,127,4095,4096};
 for(unsigned shape=0;shape<8;shape++){Fixture f(shape);
 for(unsigned mark=0;mark<3;mark++)for(U start:starts)for(unsigned maxmode=0;maxmode<3;maxmode++)for(unsigned positioned=0;positioned<2;positioned++){
  U maximum=maxmode==0?start+65:maxmode==1?~U(0):start?start-1:0;
  Cursor initial=f.start(start,positioned),source=initial,model=initial;reads.clear();observedCursor=&source;void *expected=saved_xarray_original(&source,maximum,mark);auto originalReads=reads;
  bool modelMatch=reference(&model,maximum,mark)==expected && same(source,model);
  for(unsigned quantum:{1,4,16}){
   auto step=quantum==1?saved_xarray_1:quantum==4?saved_xarray_4:saved_xarray_16;
   Cursor actual=initial;auto record=std::make_unique<Guarded>();record->state[0]=maximum;record->state[1]=mark;
   reads.clear();observedCursor=&actual;U status=0,pending=0,calls=0;unsigned reloc=0;bool canary=true;
   while(status==0 && calls<1000){status=step(&actual,record->state.data());calls++;canary&=record->before==0x11223344&&record->after==0x55667788;if(status==0){pending++;auto fresh=std::make_unique<Guarded>(*record);if(fresh.get()==record.get())reloc++;record.swap(fresh);}}
   bool trace=reads==originalReads;bool correct=status==1&&ptr(record->state[3])==expected&&same(actual,source);
   auto final=*record;Cursor finalCursor=actual;bool done=step(&actual,record->state.data())==1&&std::memcmp(&final,record.get(),sizeof(final))==0&&same(actual,finalCursor);
   record->state[2]=99;auto bad=*record;bool invalid=step(&actual,record->state.data())==2&&std::memcmp(&bad,record.get(),sizeof(bad))==0&&same(actual,finalCursor);
   bool nullChecked=step(&actual,nullptr)==2 && step(nullptr,record->state.data())==2;
   // A fresh function entry at each pending boundary loses the live advance flag.
   observedCursor=nullptr;Guarded wrong;wrong.state[0]=maximum;wrong.state[1]=mark;Cursor wrongCursor=initial;U wrongStatus=0;unsigned wrongCalls=0;
   while(wrongStatus==0&&wrongCalls++<1000){wrongStatus=step(&wrongCursor,wrong.state.data());if(wrongStatus==0)wrong.state[2]=0;}
   bool wrongDiff=wrongStatus!=1||ptr(wrong.state[3])!=expected||!same(wrongCursor,source);
   errors+=!correct||!trace||!modelMatch||!done||!invalid||!nullChecked||!canary||reloc;cases++;allpending+=pending;
   unsigned kind=bits(source.node)>3?4:unsigned(bits(source.node));
   std::printf("%u,%u,%llu,%u,%u,%u,%llu,%llu,%u,%u,%u,%u,%llu,%llu,%zu,%u,%u,%u,%u,%u,%u,%u\n",shape,mark,(unsigned long long)start,maxmode,positioned,quantum,(unsigned long long)bits(expected),(unsigned long long)source.index,kind,correct,modelMatch,trace,(unsigned long long)pending,(unsigned long long)calls,originalReads.size(),reloc,done,invalid,canary,wrongDiff,wrongStatus==1,nullChecked);
  }
 }
 }
 std::fprintf(stderr,"cases=%u errors=%u pending=%llu null_checks=1\n",cases,errors,(unsigned long long)allpending);return errors?1:0;
}
