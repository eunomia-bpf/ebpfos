// SPDX-License-Identifier: GPL-2.0-only
struct Blob {
 int fd=-1;unsigned size=0,offset=0;std::vector<unsigned char> bytes;
 void locate(bpf_object *object,bpf_map *map,const char *section,const char *variable,unsigned extent){
  if(!map)std::exit(3);fd=bpf_map__fd(map);size=bpf_map__value_size(map);
  auto *btf=bpf_object__btf(object);int id=btf__find_by_name_kind(btf,section,BTF_KIND_DATASEC);bool found=false;
  if(id>=0){auto *type=btf__type_by_id(btf,id);for(unsigned i=0;i<btf_vlen(type);++i){auto &info=btf_var_secinfos(type)[i];auto *var=btf__type_by_id(btf,info.type);
   if(!strcmp(btf__name_by_offset(btf,var->name_off),variable)){if(info.size!=extent){fprintf(stderr,"extent %s: %u expected %u\n",variable,info.size,extent);std::exit(3);}offset=info.offset;found=true;}}}
  if(fd<0 || !found || offset+extent>size){fprintf(stderr,"locate %s: fd %d found %d offset %u extent %u size %u\n",variable,fd,found,offset,extent,size);std::exit(3);}bytes.resize(size);
 }
 void read(void *target,unsigned extent){unsigned key=0;int error=bpf_map_lookup_elem(fd,&key,bytes.data());if(error){fprintf(stderr,"map read fd %d error %d errno %d\n",fd,error,errno);std::exit(3);}memcpy(target,bytes.data()+offset,extent);}
 void write(const void *source,unsigned extent){unsigned key=0;int error=bpf_map_lookup_elem(fd,&key,bytes.data());if(error){fprintf(stderr,"map write lookup fd %d error %d errno %d\n",fd,error,errno);std::exit(3);}memcpy(bytes.data()+offset,source,extent);error=bpf_map_update_elem(fd,&key,bytes.data(),BPF_ANY);if(error){fprintf(stderr,"map write fd %d error %d errno %d\n",fd,error,errno);std::exit(3);}}
};
