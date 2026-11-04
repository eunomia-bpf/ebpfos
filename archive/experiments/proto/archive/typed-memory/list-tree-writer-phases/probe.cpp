// SPDX-License-Identifier: GPL-2.0-only
// Native-only observations: never dereference poison or inactive tree links.
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <vector>
#include <algorithm>
extern "C" {
#include <linux/types.h>
#include <linux/rbtree_types.h>
void proto_list_init(list_head*);
void proto_list_add(list_head*,list_head*);
void proto_list_del(list_head*);
void proto_hlist_init(hlist_node*);
void proto_hlist_add(hlist_node*,hlist_head*);
void proto_hlist_del(hlist_node*);
void proto_rb_clear(rb_node*);
void proto_rb_link(rb_node*,rb_node*,rb_node**);
void rb_insert_color(rb_node*,rb_root*);
void rb_erase(rb_node*,rb_root*);
void list_sort(void*,list_head*,int(*)(void*,const list_head*,const list_head*));
}
struct Item { list_head list{};hlist_node hash{};rb_node tree{};unsigned key,id; };
struct Sort { std::vector<Item> *items;unsigned calls=0,withNull=0,maxNull=0,withNullPrev=0,maxNullPrev=0; };
static unsigned failures=0;
static void check(bool v) { failures+=!v; }
static int compare(void *priv,const list_head *a,const list_head *b) {
  auto &s=*static_cast<Sort*>(priv);unsigned nulls=0,prevNulls=0;
  for(auto &n:*s.items){nulls+=n.list.next==nullptr;prevNulls+=n.list.prev==nullptr;}
  ++s.calls;s.withNull+=nulls!=0;s.maxNull=std::max(s.maxNull,nulls);
  s.withNullPrev+=prevNulls!=0;s.maxNullPrev=std::max(s.maxNullPrev,prevNulls);
  auto *x=reinterpret_cast<const Item*>(a),*y=reinterpret_cast<const Item*>(b);
  return int(x->key)-int(y->key);
}
static void row(unsigned seed,unsigned n,const char *type,const char *phase,const char *field,
                unsigned slots,unsigned nulls,unsigned poison,unsigned visits=1) {
  printf("DATA %u,%u,%s,%s,%s,%u,%u,%u,%u\n",seed,n,type,phase,field,slots,nulls,poison,visits);
}
static void lists(unsigned seed,unsigned n,std::vector<Item> &v,const char *phase) {
  unsigned next=0,prev=0,pnext=0,pprev=0;
  for(auto &x:v) {
    next+=!x.list.next;prev+=!x.list.prev;
    pnext+=uintptr_t(x.list.next)==0xdead000000000100ULL;
    pprev+=uintptr_t(x.list.prev)==0xdead000000000122ULL;
  }
  row(seed,n,"list_head",phase,"next",n,next,pnext);row(seed,n,"list_head",phase,"prev",n,prev,pprev);
}
static void hashes(unsigned seed,unsigned n,std::vector<Item> &v,hlist_head &h,const char *phase) {
  unsigned next=0,prev=0;for(auto &x:v){next+=!x.hash.next;prev+=!x.hash.pprev;}
  row(seed,n,"hlist_node",phase,"next",n,next,0);row(seed,n,"hlist_node",phase,"pprev",n,prev,0);
  row(seed,n,"hlist_head",phase,"first",1,!h.first,0);
}
static void trees(unsigned seed,unsigned n,std::vector<Item> &v,const char *phase) {
  unsigned left=0,right=0,parent=0;for(auto &x:v) {
    left+=!x.tree.rb_left;right+=!x.tree.rb_right;parent+=(x.tree.__rb_parent_color&~3UL)==0;
  }
  row(seed,n,"rb_node",phase,"rb_left",n,left,0);row(seed,n,"rb_node",phase,"rb_right",n,right,0);
  row(seed,n,"rb_node",phase,"masked_parent",n,parent,0);
}
int main() {
  printf("COLUMNS seed,population,type,phase,field,slots,null_slots,poison_slots,visits\n");
  for(unsigned seed=0;seed<3;++seed)for(unsigned n:{0,1,2,3,4,7,8,16,31,32,64,127}) {
    std::vector<Item> v(n);list_head head;proto_list_init(&head);hlist_head hash{};rb_root root{};
    lists(seed,n,v,"fresh_zero");hashes(seed,n,v,hash,"fresh_zero");trees(seed,n,v,"fresh_zero");
    for(unsigned i=0;i<n;++i) {
      auto &x=v[i];x.id=i;x.key=(i*37+seed*11)%17;
      proto_list_init(&x.list);proto_hlist_init(&x.hash);proto_rb_clear(&x.tree);
    }
    lists(seed,n,v,"constructed");hashes(seed,n,v,hash,"constructed");trees(seed,n,v,"constructed");
    for(auto &x:v){proto_list_add(&x.list,&head);proto_hlist_add(&x.hash,&hash);}
    lists(seed,n,v,"linked");hashes(seed,n,v,hash,"linked");
    Sort s{&v};list_sort(&s,&head,compare);
    row(seed,n,"list_head","sort_callback","next",n,s.maxNull,0,s.calls);
    row(seed,n,"list_head","sort_callback","observations_with_null",s.calls,s.withNull,0,s.calls);
    row(seed,n,"list_head","sort_callback","prev",n,s.maxNullPrev,0,s.calls);
    row(seed,n,"list_head","sort_callback","observations_with_null_prev",s.calls,s.withNullPrev,0,s.calls);
    lists(seed,n,v,"sorted");
    std::vector<unsigned> expect(n);for(unsigned i=0;i<n;++i)expect[i]=i;
    std::stable_sort(expect.begin(),expect.end(),[&](unsigned a,unsigned b){return v[a].key<v[b].key;});
    list_head *at=head.next,*prev=&head;
    for(unsigned i:expect){check(at==&v[i].list);check(at->prev==prev);prev=at;at=at->next;}
    check(at==&head && head.prev==prev);
    for(auto &x:v) {
      rb_node **link=&root.rb_node,*parent=nullptr;
      while(*link) {
        parent=*link;auto *other=reinterpret_cast<Item*>(reinterpret_cast<char*>(parent)-offsetof(Item,tree));
        link=(x.key<other->key || (x.key==other->key && x.id<other->id))?&parent->rb_left:&parent->rb_right;
      }
      proto_rb_link(&x.tree,parent,link);rb_insert_color(&x.tree,&root);
    }
    trees(seed,n,v,"linked");
    unsigned nullChildren=0,rootParents=0;
    for(auto &x:v){nullChildren+=!x.tree.rb_left;nullChildren+=!x.tree.rb_right;rootParents+=(x.tree.__rb_parent_color&~3UL)==0;}
    check(!n || (nullChildren==n+1 && rootParents==1));
    for(auto &x:v){proto_list_del(&x.list);proto_hlist_del(&x.hash);rb_erase(&x.tree,&root);}
    check(head.next==&head && head.prev==&head && !hash.first && !root.rb_node);
    lists(seed,n,v,"unlinked_poison");hashes(seed,n,v,hash,"unlinked_reset");trees(seed,n,v,"unlinked_inactive");
    for(auto &x:v){proto_list_init(&x.list);proto_rb_clear(&x.tree);}
    lists(seed,n,v,"reconstructed");trees(seed,n,v,"reconstructed");
  }
  printf("CHECK failures=%u cases=36\n",failures);return failures?1:0;
}
