typedef unsigned long word;
struct bytes { unsigned char data[16]; const void *marker; };
struct list_head { struct list_head *next,*prev; };
__attribute__((noinline)) word read_link_with_output(struct list_head *head,word *output) {
 if(!head || !head->next) { *output=7; return 3; }
 *output=(head->next->prev==head) ^ (head->next->next==head);
 return *output ^ (word)(head->prev==head->next);
}
__attribute__((noinline)) void store_bytes(void *destination,word a,word b) {
 unsigned char *p=destination;
 for(unsigned i=0;i<16;++i)p[i]=(unsigned char)((a>>(i&7))^(b>>(7-(i&7)))^(29*i));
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
 word output;
 word links=read_link_with_output(&first,&output);
 return fold_bytes(&bytes[0])^(fold_bytes(&bytes[1])*129)^links^(output*129);
}
char control_license[] __attribute__((section("license")))="GPL";
struct request { word argument[5], result; };
__attribute__((section("syscall"))) int __v_scalar_driver(struct request *request) {
 request->result=observe_bytes(request->argument[0],request->argument[1]);
 return 0;
}
