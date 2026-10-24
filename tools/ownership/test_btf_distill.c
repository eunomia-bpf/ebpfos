// SPDX-License-Identifier: GPL-2.0-only
/* A base containing only a void prototype distills to an empty base. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdio.h>
static int check(int argument)
{
 struct btf *base=btf__new_empty(), *split, *distilled=NULL, *result=NULL, *parsed=NULL;
 const struct btf_type *function,*prototype;
 const void *bytes;unsigned int size;int proto,id,error=1;
 if(libbpf_get_error(base))return 1;
 if(argument&&btf__add_int(base,"int",4,BTF_INT_SIGNED)<0)goto out;
 proto=btf__add_func_proto(base,0);if(proto<0)goto out;
 if(argument&&btf__add_func_param(base,"value",1)<0)goto out;
 split=btf__new_empty_split(base);if(libbpf_get_error(split))goto out;
 id=btf__add_func(split,"changed",BTF_FUNC_GLOBAL,proto);
 if(id<0||btf__add_decl_tag(split,"bpf_kfunc",id,-1)<0)goto split_out;
 if(btf__distill_base(split,&distilled,&result))goto split_out;
 bytes=btf__raw_data(result,&size);parsed=btf__new_split(bytes,size,distilled);
 if(libbpf_get_error(parsed)){parsed=NULL;goto split_out;}
 if(btf__dedup(parsed,NULL))goto split_out;
 id=btf__find_by_name_kind(parsed,"changed",BTF_KIND_FUNC);if(id<=0)goto split_out;
 function=btf__type_by_id(parsed,id);prototype=btf__type_by_id(parsed,function->type);
 if(!prototype||!btf_is_func_proto(prototype)||prototype->type||btf_vlen(prototype)!=argument)goto split_out;
 if(argument){const struct btf_type*t=btf__type_by_id(parsed,btf_params(prototype)[0].type);if(!t||!btf_is_int(t)||t->size!=4||btf_int_encoding(t)!=BTF_INT_SIGNED)goto split_out;}
 error=0;
split_out:
 btf__free(parsed);btf__free(result);btf__free(distilled);btf__free(split);
out:
 btf__free(base);printf("%s,%s\n",argument?"nonempty_base":"empty_base",error?"fail":"pass");return error;
}
int main(void){int a=check(0),b=check(1);return a||b;}
