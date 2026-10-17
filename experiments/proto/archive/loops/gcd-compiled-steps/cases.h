// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <algorithm>
#include <cstdint>
#include <vector>
using U=uint64_t;
static U oracle(U a,U b){while(b){U remainder=a%b;a=b;b=remainder;}return a;}
template<class F> static void each_input(F run){
 for(U a=0;a<32;a++)for(U b=0;b<32;b++)run("u5-grid",a,b);
 std::vector<U> edges={0,1,2,3,UINT64_MAX,UINT64_MAX-1};
 for(unsigned bit:{0,1,2,3,7,15,31,32,47,62,63}){U p=U(1)<<bit;edges.push_back(p);edges.push_back(p-1);edges.push_back(p+1);}
 std::sort(edges.begin(),edges.end());edges.erase(std::unique(edges.begin(),edges.end()),edges.end());
 for(U a:edges)for(U b:edges)run("width-edges",a,b);
 U seed=0x9264849792abcdefULL;
 auto random_word=[&](){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;};
 for(unsigned i=0;i<256;i++){U a=random_word(),b=random_word();run("random-u64",a,b);}
 for(unsigned i=0;i<128;i++){U a=3*(random_word()>>2),b=3*(random_word()>>2);run("common-three",a,b);}
}
