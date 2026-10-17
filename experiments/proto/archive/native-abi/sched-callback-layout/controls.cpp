// SPDX-License-Identifier: GPL-2.0-only
#define main earlier_layout_main
#include "layout.cpp"
#undef main
struct Types{btf *b;unsigned root;};
static Types make(unsigned variant){
 auto *b=btf__new_empty();int i32=btf__add_int(b,"int",4,BTF_INT_SIGNED),i64=btf__add_int(b,"long",8,BTF_INT_SIGNED),vptr=btf__add_ptr(b,0);
 unsigned arg=vptr;if(variant==4)arg=btf__add_ptr(b,btf__add_const(b,0));if(variant==3)arg=i64;
 int proto=btf__add_func_proto(b,variant==1?i64:i32);btf__add_func_param(b,"object",arg);if(variant==2)btf__add_func_param(b,"extra",i32);
 int ptr=btf__add_ptr(b,proto);int root=btf__add_struct(b,"callback_holder",variant==5?16:8);btf__add_field(b,"callback",ptr,variant==6?8:0,0);return {b,unsigned(root)};
}
int main(){auto native=make(0);printf("control,current_accepts,strict_accepts\n");const char *names[]={"equal_callback","different_return","extra_argument","different_argument","pointee_const","record_size","field_offset"};
 for(unsigned i=0;i<7;i++){auto other=make(i);Failure f;bool current=compare(native.b,native.root,other.b,other.root,0,false,false,"root",f);f={};bool strict=compare(native.b,native.root,other.b,other.root,0,false,true,"root",f);if(current||strict!=(i==0))return 2;printf("%s,%u,%u\n",names[i],current,strict);btf__free(other.b);}
 btf__free(native.b);return 0;
}
