// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "fixture.h"
#include <vector>
#include <algorithm>
#include <cstring>
#include <cstdlib>
struct Node {U64 start,end,flags,desc;unsigned parent;};
struct Plan {unsigned id,kind,variant;U64 start,size,flags,desc;std::vector<Node> nodes;};
static inline std::vector<Plan> plans() {
 std::vector<Plan> out;
 auto add=[&](unsigned kind,unsigned variant,std::vector<Node> nodes,std::vector<std::pair<U64,U64>> queries) {
  for(auto query:queries)for(U64 flags:{0ULL,1ULL,3ULL,1ULL<<63})for(U64 desc:{0ULL,7ULL,8ULL})
   out.push_back({(unsigned)out.size(),kind,variant,query.first,query.second,flags,desc,nodes});
 };
 add(0,0,{{0,~0ULL,0,0,0}},{{0,1},{0,128}});
 for(unsigned count:{1u,2u,7u,64u,499u}) {
  std::vector<Node> n={{0,~0ULL,0,0,0}};
  for(unsigned i=0;i<count;i++)n.push_back({8ULL*i,8ULL*i+7,i%2?3ULL:1ULL,i%3?7ULL:8ULL,0});
  add(1,count,n,{{0,1},{7,2},{0,8ULL*count},{8ULL*count,1}});
 }
 for(unsigned pattern=0;pattern<6;pattern++) {
  std::vector<Node> n={{0,~0ULL,0,0,0},{0,127,0,7,0}};
  for(unsigned i=0;i<8;i++) {
   bool match=pattern==0 || (pattern==2 && i%2==0) || (pattern==3 && i<4) || (pattern==4 && i!=3) || pattern==5;
   n.push_back({16ULL*i,16ULL*i+15,match?1ULL:0ULL,pattern==5 && i%2?8ULL:7ULL,1});
  }
  add(2,pattern,n,{{0,128},{0,64},{32,32},{48,1},{0,160}});
 }
 for(unsigned depth:{2u,3u,7u,64u,256u})for(unsigned tail:{0u,1u,2u}) {
  std::vector<Node> n={{0,~0ULL,0,0,0},{0,4095,0,7,0}};
  for(unsigned i=0;i<depth;i++)n.push_back({0,1023,(tail==1 && i+1==depth)?1ULL:0ULL,7,i+1});
  if(tail==2)n.push_back({2048,3071,1,7,1});
  add(3,depth*3+tail,n,{{0,4096},{2048,1024},{0,512}});
 }
 for(unsigned seed=0;seed<8;seed++) {
  std::vector<Node> n={{0,~0ULL,0,0,0}};
  for(unsigned top=0;top<4;top++) {
   unsigned parent=n.size();U64 base=top*1024;
   n.push_back({base,base+1023,(top+seed)%4,7+(top+seed)%2,0});
   for(unsigned child=0;child<4;child++) {
    unsigned middle=n.size();U64 start=base+child*256;
    n.push_back({start,start+255,(seed+child)%4,7+(seed+child)%2,parent});
    for(unsigned leaf=0;leaf<2;leaf++)n.push_back({start+leaf*128,start+leaf*128+127,(leaf+top+seed)%4,7+(leaf+top+seed)%2,middle});
   }
  }
  add(4,seed,n,{{0,4096},{512,1024},{1023,2},{4096,1}});
 }
 // Inclusive endpoint arithmetic at the top of the address space, without wrap.
 add(5,0,{{0,~0ULL,0,0,0},{~0ULL-127,~0ULL,1ULL<<63,7,0}},{{~0ULL-127,128},{~0ULL,1},{~0ULL-128,1}});
 return out;
}
static inline void initialize(Store &s,const Plan &p,U64 base) {
 s={};s.frame[0]=p.start;s.frame[1]=p.size;s.frame[2]=p.flags;s.frame[3]=p.desc;s.frame[5]=RESULT_SENTINEL;
 if(p.nodes.size()>MAX_NODES || !p.size || p.size-1>~0ULL-p.start)std::abort();
 std::vector<std::vector<unsigned>> children(p.nodes.size());
 for(unsigned i=1;i<p.nodes.size();i++)children[p.nodes[i].parent].push_back(i);
 auto address=[&](unsigned i){return base+RESOURCE_OFFSET+64*i;};
 for(unsigned i=0;i<p.nodes.size();i++) {
  U64 *n=s.input+RESOURCE_OFFSET/8+NODE_WORDS*i;const auto &src=p.nodes[i];
  n[0]=src.start;n[1]=src.end;n[2]=0xdeadc0defeed1234ULL;n[3]=src.flags;n[4]=src.desc;n[5]=i?address(src.parent):0;
  n[7]=children[i].empty()?0:address(children[i][0]);
  for(unsigned j=0;j+1<children[i].size();j++)s.input[RESOURCE_OFFSET/8+NODE_WORDS*children[i][j]+6]=address(children[i][j+1]);
 }
 s.control[2]=children[0].empty()?0:address(children[0][0]);
}
static inline unsigned model(const Plan &p) {
 U64 end=p.start+p.size-1;bool type=false,other=false;
 auto match=[&](const Node &n){return (n.flags&p.flags)==p.flags && (!p.desc || n.desc==p.desc);};
 auto overlaps=[&](const Node &n){return n.start<=end && n.end>=p.start;};
 for(unsigned i=1;i<p.nodes.size();i++)if(p.nodes[i].parent==0 && overlaps(p.nodes[i])) {
  const auto &top=p.nodes[i];if(match(top)){type=true;continue;}
  // Independently collect and union matching descendant intervals; do not
  // reproduce the source's pointer walk, carried cursor or early-break code.
  std::vector<std::pair<U64,U64>> intervals;
  for(unsigned j=1;j<p.nodes.size();j++)if(j!=i && match(p.nodes[j]) && overlaps(p.nodes[j])) {
   unsigned ancestor=p.nodes[j].parent;while(ancestor && ancestor!=i)ancestor=p.nodes[ancestor].parent;
   if(ancestor==i)intervals.push_back({std::max(p.start,p.nodes[j].start),std::min(end,p.nodes[j].end)});
  }
  type=type || !intervals.empty();std::sort(intervals.begin(),intervals.end());
  unsigned __int128 cursor=std::max(top.start,p.start),last=std::min(top.end,end);
  for(auto [low,high]:intervals){if(low>cursor)break;cursor=std::max(cursor,(unsigned __int128)high+1);}
  other=other || cursor<=last;
 }
 return !type?1:other?2:0;
}
