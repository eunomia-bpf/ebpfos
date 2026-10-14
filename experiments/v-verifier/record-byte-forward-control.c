typedef unsigned long word;
struct bytes { unsigned char data[16]; const void *marker; };
struct list_head { struct list_head *next,*prev; };
#ifdef RECORD_REQUIRED_OBJECT
__attribute__((noinline)) word replace_link_after_read(struct list_head *node,
    struct list_head *next,const volatile word *input) {
 word value=*input;
 node->next=next;
 node->prev=node;
 return value;
}
#endif
#ifdef RECORD_SLOT_READERS
struct read_slot { word guard; const word *value; };
__attribute__((noinline)) word observe_slot_identity(const struct read_slot *slot) {
 asm volatile("" : : "r"(slot) : "memory");
 return slot!=0;
}
__attribute__((noinline)) void update_slot_guard(struct read_slot *slot,word value) {
 slot->guard=value;
}
__attribute__((noinline)) word read_slot_with_parent_effect(struct read_slot *slot,word value) {
 update_slot_guard(slot,value);
 word identity=observe_slot_identity(slot);
 return (slot->value ? *(const volatile word *)slot->value : 7)^identity;
}
#endif
#ifdef RECORD_STORED_ADDRESS
struct address_word { word value,address; };
__attribute__((noinline)) word store_address_bits(struct address_word *object) {
 asm volatile("" : : "r"(object) : "memory");
 word value=object->value;
 object->address=(word)object;
 return value;
}
#endif
#ifdef RECORD_PATH_ACCESS
__attribute__((noinline)) word read_selected_bytes(const struct bytes *bytes,word choice) {
 /* Preserve the source compiler escape barrier; it has no machine instruction. */
 asm volatile("" : : "r"(bytes) : "memory");
 if(choice&1)return *(const volatile unsigned char *)&bytes->data[0];
 return (word)*(const void *const volatile *)&bytes->marker;
}
#endif
#ifdef RECORD_LATE_ATOMIC
struct rb_node { unsigned long __rb_parent_color;struct rb_node *rb_right,*rb_left; };
struct interval_tree_node { struct rb_node rb;unsigned long start,last,__subtree_last; };
__attribute__((noinline)) word update_tree_counter(struct rb_node *node,word delta) {
 struct interval_tree_node *tree=(void *)node;word old=delta;
 asm volatile("lock xaddq %0,%1" : "+r"(old), "+m"(tree->__subtree_last) : : "memory","cc");
 return old;
}
#endif
#ifdef RECORD_CONTAINER_READ
struct rb_node;
struct rb_root { struct rb_node *rb_node; };
struct rb_root_cached { struct rb_root rb_root; struct rb_node *rb_leftmost; };
__attribute__((noinline)) word read_cached_root(struct rb_root *root,word *output) {
 struct rb_root_cached *cached=(void *)root;
 word first=(word)cached->rb_root.rb_node,second=(word)cached->rb_leftmost;
 *output=first+second;
 return first^(second*257);
}
#ifdef RECORD_RETURNED_READ
__attribute__((noinline)) struct rb_node **read_selected_root(struct rb_root *root) {
 struct rb_root_cached *cached=(void *)root;
 return (word)cached->rb_leftmost&1 ? &cached->rb_root.rb_node : &cached->rb_leftmost;
}
#endif
#endif
__attribute__((noinline)) word read_link_with_output(struct list_head *head,word *output) {
 if(!head || !head->next) { *output=7; return 3; }
 *output=(head->next->prev==head) ^ (head->next->next==head);
 return *output ^ (word)(head->prev==head->next);
}
__attribute__((noinline)) void store_bytes(void *destination,word a,word b) {
 unsigned char *p=destination;
 for(unsigned i=0;i<16;++i) {
  p[i]=(unsigned char)((a>>(i&7))^(b>>(7-(i&7)))^(29*i));
#ifdef RECORD_OUTLINED_WRITER
  if((a+i)&1)((volatile unsigned char *)p)[i]^=0x5a;
  if((a+i)&2)((volatile unsigned char *)p)[i]+=3;
#endif
 }
}
__attribute__((noinline)) void forward_bytes(struct bytes *p,word a,word b) {
 store_bytes(p,a,b);
}
static __attribute__((noinline)) void store_marker(struct bytes *array,word index,word value) {
 struct bytes *bytes=&array[index];
 bytes->marker=(const void *)((value&255)+1);
}
__attribute__((noinline)) word fold_bytes(const struct bytes *bytes) {
 word result=0;
 for(unsigned i=0;i<16;++i)result=(result*257)^bytes->data[i];
 return result ^ (word)bytes->marker;
}
__attribute__((noinline)) word observe_bytes(word a,word b) {
 struct bytes bytes[2];
 store_marker(bytes,0,a); store_marker(bytes,1,b);
 forward_bytes(&bytes[0],a,b); forward_bytes(&bytes[1],b,a);
 struct list_head first,second;
 first.next=&second; first.prev=&second;
 second.next=&first; second.prev=&first;
#ifdef RECORD_REQUIRED_OBJECT
 word input=a*257+b;
 word copied=replace_link_after_read(&first,&second,&input);
 if(first.next!=&second || first.prev!=&first)return 0;
#endif
 word output;
 word links=read_link_with_output(&first,&output);
#if defined(RECORD_CONTAINER_READ) || defined(RECORD_LATE_ATOMIC) || defined(RECORD_PATH_ACCESS) || defined(RECORD_STORED_ADDRESS) || defined(RECORD_SLOT_READERS) || defined(RECORD_REQUIRED_OBJECT)
 word result=fold_bytes(&bytes[0])^(fold_bytes(&bytes[1])*129)^links^(output*129);
#ifdef RECORD_REQUIRED_OBJECT
 result^=copied*8191;
#endif
#ifdef RECORD_SLOT_READERS
 word first_value=a*257,second_value=b*65537;
 struct read_slot slot={0,(a&1) ? &first_value : &second_value};
 result^=read_slot_with_parent_effect(&slot,b)^(slot.guard*8191);
 slot.value=0;
 result^=read_slot_with_parent_effect(&slot,a)^(slot.guard*65537);
#endif
#ifdef RECORD_CONTAINER_READ
 struct rb_root_cached cached;
 cached.rb_root.rb_node=(struct rb_node *)((a&255)+1);
 cached.rb_leftmost=(struct rb_node *)((b&255)+1);
 word parent_output;
 result^=read_cached_root(&cached.rb_root,&parent_output)^(parent_output*65537);
#ifdef RECORD_RETURNED_READ
 struct rb_node **selected=read_selected_root(&cached.rb_root);
 result^=(word)*selected*8191;
#endif
#endif
#ifdef RECORD_LATE_ATOMIC
 struct interval_tree_node tree={0};tree.__subtree_last=a;
 word old=update_tree_counter(&tree.rb,b);
 result^=old^(tree.__subtree_last*65537);
#endif
#ifdef RECORD_PATH_ACCESS
 result^=read_selected_bytes(&bytes[0],a)^(read_selected_bytes(&bytes[1],b)*8191);
#endif
#ifdef RECORD_STORED_ADDRESS
 struct address_word object={a,0};
 word saved=store_address_bits(&object);
 result^=(saved*65537)^((object.address==(word)&object)*8191);
#endif
 return result;
#else
 return fold_bytes(&bytes[0])^(fold_bytes(&bytes[1])*129)^links^(output*129);
#endif
}
char control_license[] __attribute__((section("license")))="GPL";
struct request { word argument[5], result; };
__attribute__((section("syscall"))) int __v_scalar_driver(struct request *request) {
 request->result=observe_bytes(request->argument[0],request->argument[1]);
 return 0;
}
