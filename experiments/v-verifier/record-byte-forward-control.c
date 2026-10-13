typedef unsigned long word;
struct bytes { unsigned char data[16]; const void *marker; };
__attribute__((noinline)) void store_bytes(void *destination,word a,word b) {
 unsigned char *p=destination;
 for(unsigned i=0;i<16;++i)p[i]=(unsigned char)((a>>(i&7))^(b>>(7-(i&7)))^(29*i));
}
__attribute__((noinline)) void forward_bytes(struct bytes *p,word a,word b) {
 store_bytes(p,a,b);
}
__attribute__((noinline)) void store_marker(struct bytes *bytes,word value) {
 bytes->marker=(const void *)((value&255)+1);
}
__attribute__((noinline)) word fold_bytes(const struct bytes *bytes) {
 word result=0;
 for(unsigned i=0;i<16;++i)result=(result*257)^bytes->data[i];
 return result ^ (word)bytes->marker;
}
__attribute__((noinline)) word observe_bytes(word a,word b) {
 struct bytes bytes;
 store_marker(&bytes,a);
 forward_bytes(&bytes,a,b);
 return fold_bytes(&bytes);
}
char control_license[] __attribute__((section("license")))="GPL";
struct request { word argument[5], result; };
__attribute__((section("syscall"))) int __v_scalar_driver(struct request *request) {
 request->result=observe_bytes(request->argument[0],request->argument[1]);
 return 0;
}
