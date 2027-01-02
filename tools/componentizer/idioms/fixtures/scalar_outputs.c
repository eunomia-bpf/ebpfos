// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long word;
static unsigned int narrow;
static word wide, update, conditional;
struct scalar_record { unsigned int count; word value; };
static struct scalar_record record;
static unsigned int array[5];
struct bitfields { unsigned low:3, high:5, middle:8, tail:16; };
static struct bitfields flags;
static word memory[4];
struct indexed_record { unsigned int values[4]; };
static struct indexed_record indexed;

#ifdef SCALAR_ADDRESS_OUTPUT_CONTROL
struct address_input { word size,count,payload[2]; };
static struct address_input address_input;
static struct { word before,address;unsigned int offset,padding;word after; } address_output;
__attribute__((noinline)) word v_scalar_address_outputs(const struct address_input *source,
    word *address,unsigned int *offset,word delta)
{
    word base=(word)&source->payload;
    word candidate=base+delta;
    if(source->count!=1)return 1;
    if(candidate<base || candidate>=base+source->size)return 2;
    *(volatile word *)address=base;
    *(volatile unsigned int *)offset=(unsigned int)(candidate-base);
    return 0;
}
#endif

#ifdef LOADED_ADDRESS_JOIN_CONTROL
struct joined_input { const word *first,*second; };
struct joined_output { word guard; const word *saved; word value; };
static struct joined_input joined_input;
static struct { word before;struct joined_output record;word after; } joined_state;
__attribute__((noinline)) word v_loaded_address_joins(const struct joined_input *source,
    struct joined_output *output,word n)
{
    const word *first=*(const word *const volatile *)&source->first;
    const word *second=*(const word *const volatile *)&source->second;
    const word *chosen;
    if(n&1) { chosen=first;__asm__ volatile("" : : : "memory"); }
    else { chosen=second;__asm__ volatile("" : : : "memory"); }
    if(n&2)chosen=0;
    output->saved=chosen;
    output->value=(chosen==first ? 1 : 0) | (chosen==second ? 2 : 0) | (chosen==0 ? 4 : 0);
    return output->value^n;
}
#endif

#ifdef CONST_UNION_OUTPUT_CONTROL
struct const_union_output {
    word guard;
    union { const unsigned int reader; unsigned int writer; } count;
    unsigned int padding;
    word state;
    union { struct { void *next,*prev; } list; unsigned int number; } links;
    void __attribute__((btf_type_tag("rcu"))) *rcu;
};
static struct { word before;struct const_union_output record;word after; } const_union_state;
__attribute__((noinline)) word v_const_union_outputs(struct const_union_output *p,word n,word value)
{
    __builtin_memset(p,0,sizeof(*p));
    *(void *volatile *)&p->links.list.next=&p->links;
    *(void *volatile *)&p->links.list.prev=&p->links;
    p->count.writer=(n&2) ? ~0U : (unsigned int)value;
    if(n&1)__atomic_fetch_add(&p->count.writer,(unsigned int)n,__ATOMIC_SEQ_CST);
    *(volatile word *)&p->state=value^n;
    return p->count.reader^p->state;
}
#endif

#ifdef LOCAL_READ_SLOT_CONTROL
struct local_read_input { const word *value; word tag; };
struct local_read_iterator { word guard; const word *value; word tag; };
static struct local_read_input local_read_input;
__attribute__((noinline)) word v_local_iterator_read(const struct local_read_iterator *iterator,word mask)
{
    __asm__ volatile("" : : : "memory");
    const word *p=iterator->value;
    return (p ? *(const volatile word *)p : 0)^iterator->tag^mask;
}
__attribute__((noinline)) word v_local_read_slots(const struct local_read_input *input,word mask)
{
    struct local_read_iterator iterator={mask^0xabcdefUL,input->value,input->tag};
    word result=v_local_iterator_read(&iterator,mask);
    return result^(iterator.value==input->value ? 0x765432UL : 0)^iterator.guard;
}
#endif

#ifdef SAVED_READ_CALL_CONTROL
struct saved_options { word value; const word *gate; };
struct saved_call_state { const struct saved_options *saved; word flags,guard; };
static struct saved_options saved_options;
static struct saved_call_state saved_call_state;
__attribute__((noinline)) word v_saved_option_flags(word mask,const struct saved_options *p)
{
    if (!p) return 0;
    __asm__ volatile("" : : : "memory");
    return (p->value&7) | (p->gate ? 8 : 0) | (mask&16);
}
__attribute__((noinline)) word v_saved_read_calls(struct saved_call_state *state,
    const struct saved_options *options,word mask)
{
    word flags=v_saved_option_flags(mask,options);
    state->saved=options;
    state->flags=(state->flags&~31UL)|flags;
    return state->flags;
}
#endif

#ifdef NATIVE_ATOMIC_OUTPUT_CONTROL
struct native_atomic_node { word tag; struct native_atomic_node *next; };
struct native_atomic_record {
#ifdef NATIVE_ENCLOSING_ATOMIC_OUTPUT_CONTROL
    word prefix[2];struct native_atomic_node node;
#endif
    unsigned int count; void *reserved; word guard;
};
static struct native_atomic_record native_atomic;
#ifdef NATIVE_ENCLOSING_ATOMIC_OUTPUT_CONTROL
typedef struct native_atomic_node native_atomic_input;
#else
typedef struct native_atomic_record native_atomic_input;
#endif
__attribute__((noinline)) word v_native_atomic_outputs(native_atomic_input *view,
                                                       word add, word unused)
{
#ifdef NATIVE_ENCLOSING_ATOMIC_OUTPUT_CONTROL
    struct native_atomic_record *p=(void *)((char *)view-__builtin_offsetof(struct native_atomic_record,node));
#else
    struct native_atomic_record *p=view;
#endif
    unsigned int old=(unsigned int)add;
    __asm__ volatile("lock xaddl %0,%1" : "+r"(old), "+m"(p->count) : : "memory", "cc");
    unsigned int increment=1,decrement=~0U;
    __asm__ volatile("lock xaddl %0,%1" : "+r"(increment), "+m"(p->count) : : "memory", "cc");
    __asm__ volatile("lock xaddl %0,%1" : "+r"(decrement), "+m"(p->count) : : "memory", "cc");
    word old_wide=add;
    __asm__ volatile("lock xaddq %0,%1" : "+r"(old_wide), "+m"(p->guard) : : "memory", "cc");
    return (((word)old<<32) | p->count) ^ old_wide;
}
#endif

#ifdef CURSOR_RESULT_OUTPUT_CONTROL
__attribute__((noinline)) unsigned char *v_cursor_outputs(unsigned char *p,word n,word value)
{
    unsigned char *q=p;
    __asm__ volatile("" : : : "memory");
    #pragma clang loop unroll(disable)
    for(unsigned i=0;i<8;++i) {
        *(volatile unsigned char *)q++=(unsigned char)(value>>(i*8));
        if((n>>i)&1)*q++=(unsigned char)(value^i);
    }
    *q=0;
    __asm__ volatile("" : : : "memory");
    return q;
}
#endif

#ifdef CURSOR_MEMBER_OUTPUT_CONTROL
struct cursor_buffer { word words[4]; };
__attribute__((noinline)) unsigned char *v_cursor_chunk(unsigned char *p,word value)
{
    *(volatile word *)p=value;
    return p+8;
}
__attribute__((noinline)) word v_cursor_member_outputs(
    struct cursor_buffer *view __attribute__((btf_decl_tag("arg:nonnull"))),word n,word value)
{
    unsigned char *p=(void *)view;
    p[23]=(unsigned char)n;
    unsigned char *q=v_cursor_chunk(p,value);
    v_cursor_chunk(q,value^n);
    return (word)(q-p)^n^*(volatile word *)p;
}
#endif

#ifdef BOUNDED_POINTER_OUTPUT_CONTROL
__attribute__((noinline)) word v_loop_byte_outputs(unsigned char *p,word n,word value)
{
    unsigned char *q=p;
    __asm__ volatile("" : : : "memory");
    #pragma clang loop unroll(disable)
    for(unsigned i=0;i<8;++i) {
        *(volatile unsigned char *)q++=(unsigned char)(value>>(i*8));
        if((n>>i)&1)*q++=(unsigned char)(value^i);
    }
    *q=0;
    __asm__ volatile("" : : : "memory");
    return p[0]^((word)p[7]<<8)^((word)p[15]<<16);
}
#endif

__attribute__((noinline)) void v_scalar_outputs(unsigned int *small, word *large, word a, word b)
{
    *small=(unsigned int)(a*b+(a>>32));
    *large=(a^b) + (a<<17) - (b>>11);
}

__attribute__((noinline)) word v_scalar_update(volatile word *p, word n)
{
    word old=*p;
    *p=old+n;
    return old;
}

__attribute__((noinline)) word v_scalar_conditional(volatile word *p, word n, word value)
{
    if (!(n & 1))
        return 0;
    *p=value;
    return 1;
}

__attribute__((noinline)) word v_scalar_atomic(unsigned int *p, unsigned int add,
                                             unsigned int expected, unsigned int replacement)
{
    unsigned int old=__atomic_fetch_add(p,add,__ATOMIC_SEQ_CST);
    __atomic_compare_exchange_n(p,&expected,replacement,0,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);
    return ((word)old<<32) | expected;
}

__attribute__((noinline)) word v_scalar_forward(volatile word *p, word n, word value)
{
    return v_scalar_conditional(p,n,value);
}

__attribute__((noinline)) word v_record_update(struct scalar_record *p, word n, word value)
{
    if (n & 1) {
        p->count += (unsigned int)n;
        p->value = value;
    }
    return p->count ^ p->value;
}

__attribute__((noinline)) word v_record_forward(struct scalar_record *p, word n, word value)
{
    return v_record_update(p,n,value);
}

__attribute__((noinline)) word v_array_outputs(unsigned int *p,word n,word value)
{
    p[0]=(unsigned int)n;
    p[2]=(unsigned int)(value>>32);
    if (n & 1)
        p[4]=(unsigned int)value;
    return (word)p[0]+p[2]+p[4];
}

__attribute__((noinline)) word v_bitfield_outputs(struct bitfields *p,word n,word value)
{
    p->low=n;
    if(n&1)p->high=value>>3;
    p->middle+=value;
    p->tail^=value>>8;
    return p->low|((word)p->high<<3)|((word)p->middle<<8)|((word)p->tail<<16);
}

__attribute__((noinline)) unsigned int v_scalar_member_update(unsigned int *p,word n)
{
    if(n&1)
        *p+=(unsigned int)n;
    return *p;
}

__attribute__((noinline)) word v_record_scalar_members(struct scalar_record *p,word n,word value)
{
    word count=v_scalar_member_update(&p->count,n);
    word written=v_scalar_conditional(&p->value,n,value);
    return count^p->value^written;
}

__attribute__((noinline)) word v_fixed_memory_outputs(unsigned char *p,word n,word value)
{
    if(n&1)
        __builtin_memmove(p+8,p,24);
    if(n&2)
        __builtin_memset(p+8,(unsigned char)value,24);
    return *(word *)(p+8)^*(word *)(p+24);
}

__attribute__((noinline)) word v_bounded_record_outputs(struct indexed_record *p,word n,word value)
{
    p->values[n&3]+=(unsigned int)value;
    return p->values[(n+1)&3]^p->values[(n+2)&3];
}

__attribute__((noinline)) word v_bounded_byte_outputs(unsigned int *p,word n,word value)
{
    p[(n+1)&3]=(unsigned int)(value>>32);
    return p[(n+2)&3];
}

__attribute__((noinline)) word v_bounded_record_atomic(struct indexed_record *p,word n)
{
    return __atomic_fetch_add(&p->values[(n+2)&3],(unsigned int)n,__ATOMIC_SEQ_CST);
}

// Common scalar union storage needs no active-member or pointer assumption.
struct union_page { volatile word flags; void *link; };
struct union_view { volatile word flags; word count; };
struct union_record { union { struct union_page page; struct union_view view; } data; word guard; };
static struct union_record union_record;
__attribute__((noinline)) word v_common_union_dirty(struct union_record *p)
{
    if (!(p->data.page.flags&16))
        return !(__atomic_fetch_or(&p->data.page.flags,16,__ATOMIC_SEQ_CST)&16);
    return 0;
}

// Mixed record updates retain writable scalar bytes; nested links only read.
struct linked_flags { volatile unsigned int flags; };
struct linked_writer { word value; const struct linked_flags *link; };
static struct linked_flags linked_flags;
static struct linked_writer linked_writer;
__attribute__((noinline)) word v_record_nested_read(struct linked_writer *p,word n,word value)
{
    word flag=p->link ? p->link->flags : 0;
    if ((n&1) && !(flag&32))
        p->value+=value;
    return p->value^flag;
}

// Enclosing scalar fields use the suffix beginning at the source member.
struct member_node { word tag; struct member_node *next; };
struct enclosing_writer { word prefix[2]; struct member_node node; word value,guard; };
static struct member_node enclosing_child;
static struct enclosing_writer enclosing_writer;
__attribute__((noinline)) word v_enclosing_record_update(struct member_node *node,word n)
{
    struct enclosing_writer *p=(void *)((char *)node-__builtin_offsetof(struct enclosing_writer,node));
    word child=node->next ? node->next->tag : 0;
    if(n&1)
        p->value+=child+node->tag;
    return p->value^child^node->tag;
}

__attribute__((noinline,optnone,section("syscall"))) int __v_scalar_driver(word *input)
{
#ifdef SCALAR_ADDRESS_OUTPUT_CONTROL
    address_input.size=(input[0]&31)+1;
    address_input.count=(input[0]&64) ? 2 : 1;
    address_input.payload[0]=input[1];address_input.payload[1]=input[2];
    address_output.before=input[3];address_output.after=input[5];
    address_output.address=input[1];address_output.offset=(unsigned int)input[2];
    address_output.padding=(unsigned int)input[4];
    word delta=input[4]&63;
    word result=v_scalar_address_outputs(&address_input,&address_output.address,
        &address_output.offset,delta);
    word address_ok=address_output.address==(result ? input[1] : (word)&address_input.payload);
    word offset_ok=address_output.offset==(result ? (unsigned int)input[2] : (unsigned int)delta);
    word untouched=address_output.before==input[3] && address_output.after==input[5] &&
        address_output.padding==(unsigned int)input[4] && address_input.payload[0]==input[1] &&
        address_input.payload[1]==input[2];
    input[2]=result;input[3]=address_ok;input[4]=offset_ok;input[5]=untouched;
    return 0;
#endif
#ifdef LOADED_ADDRESS_JOIN_CONTROL
    wide=input[1];update=input[3];
    joined_input.first=(input[0]&4) ? &wide : 0;
    joined_input.second=(input[0]&8) ? &update : 0;
    joined_state.before=input[3];joined_state.after=input[5];
    joined_state.record.guard=input[4];
    word result=v_loaded_address_joins(&joined_input,&joined_state.record,input[0]);
    word identities=(joined_state.record.saved==joined_input.first ? 1 : 0) |
        (joined_state.record.saved==joined_input.second ? 2 : 0) |
        (joined_state.record.saved==0 ? 4 : 0);
    word untouched=(joined_state.before==input[3]) && (joined_state.after==input[5]) &&
        (joined_state.record.guard==input[4]);
    input[2]=result;input[3]=joined_state.record.value;input[4]=identities;input[5]=untouched;
    return 0;
#endif
#ifdef CONST_UNION_OUTPUT_CONTROL
    const_union_state.before=input[3];
    const_union_state.after=input[5];
    word result=v_const_union_outputs(&const_union_state.record,input[0],input[1]);
    word untouched=(const_union_state.before==input[3]) && (const_union_state.after==input[5]);
    input[2]=result;
    input[3]=const_union_state.record.count.reader;
    input[4]=const_union_state.record.state;
    input[5]=untouched && const_union_state.record.guard==0 && const_union_state.record.padding==0 &&
        const_union_state.record.links.list.next==&const_union_state.record.links &&
        const_union_state.record.links.list.prev==&const_union_state.record.links &&
        const_union_state.record.rcu==0;
    return 0;
#endif
#ifdef LOCAL_READ_SLOT_CONTROL
    wide=input[1];
    local_read_input.value=(input[0]&1) ? &wide : (void *)0;
    local_read_input.tag=input[2];
    input[2]=v_local_read_slots(&local_read_input,input[4]);
    input[3]=local_read_input.value==((input[0]&1) ? &wide : (void *)0);
    input[4]=local_read_input.tag;
    input[5]=wide;
    return 0;
#endif
#ifdef SAVED_READ_CALL_CONTROL
    saved_options.value=input[1];
    saved_options.gate=(input[0]&2) ? &wide : (void *)0;
    saved_call_state.saved=(void *)0;
    saved_call_state.flags=input[2];
    saved_call_state.guard=input[3];
    const struct saved_options *options=(input[0]&1) ? &saved_options : (void *)0;
    input[2]=v_saved_read_calls(&saved_call_state,options,input[4]);
    input[3]=saved_call_state.saved==options;
    input[4]=saved_call_state.guard;
    input[5]=saved_call_state.flags;
    return 0;
#endif
#ifdef NATIVE_ATOMIC_OUTPUT_CONTROL
    {
    word old=input[1],add=input[2],guard=input[3];
    native_atomic.count=(unsigned int)old;native_atomic.reserved=0;native_atomic.guard=guard;
#ifdef NATIVE_ENCLOSING_ATOMIC_OUTPUT_CONTROL
    native_atomic.prefix[0]=input[4];native_atomic.prefix[1]=input[5];
    native_atomic.node.tag=input[0];native_atomic.node.next=0;
    word result=v_native_atomic_outputs(&native_atomic.node,add,input[4]);
#else
    word result=v_native_atomic_outputs(&native_atomic,add,input[4]);
#endif
#ifdef NATIVE_ENCLOSING_ATOMIC_OUTPUT_CONTROL
    input[0]=result;input[1]=native_atomic.count;input[2]=native_atomic.guard;
    input[3]=native_atomic.prefix[0];input[4]=native_atomic.prefix[1];
    input[5]=native_atomic.node.tag ^ (native_atomic.node.next!=0) ^ (native_atomic.reserved!=0);
#else
    input[0]=result;input[1]=native_atomic.count;input[2]=(unsigned int)old;
    input[3]=native_atomic.guard;input[4]=native_atomic.reserved!=0;input[5]=(unsigned int)add;
#endif
    return 0;
    }
#endif
#ifdef CURSOR_RESULT_OUTPUT_CONTROL
    word n=input[0],value=input[4];
    memory[0]=input[1];memory[1]=input[2];memory[2]=input[3];memory[3]=input[5];
    word result=(word)(v_cursor_outputs((unsigned char *)memory,n,value)-(unsigned char *)memory);
    input[0]=result;
    input[1]=memory[0];input[2]=memory[1];input[3]=memory[2];
    input[4]=memory[3];input[5]=n&255;
    return 0;
#endif
#ifdef CURSOR_MEMBER_OUTPUT_CONTROL
    {
    word n=input[0],value=input[4];
    memory[0]=input[1];memory[1]=input[2];memory[2]=input[3];memory[3]=input[5];
    word result=v_cursor_member_outputs((void *)memory,n,value);
    input[0]=result;input[1]=memory[0];input[2]=memory[1];input[3]=memory[2];
    input[4]=memory[3];input[5]=n&255;
    return 0;
    }
#endif
#ifdef BOUNDED_POINTER_OUTPUT_CONTROL
    word n=input[0],value=input[4];
    memory[0]=input[1];memory[1]=input[2];memory[2]=input[3];memory[3]=input[5];
    word result=v_loop_byte_outputs((unsigned char *)memory,n,value);
    input[0]=result;input[1]=memory[0];input[2]=memory[1];input[3]=memory[2];
    input[4]=memory[3];input[5]=n&255;
    return 0;
#endif
    if (input[0]&32768) {
        word n=input[0],old=input[1];
        enclosing_writer.prefix[0]=input[3];enclosing_writer.prefix[1]=input[4];
        enclosing_writer.node.tag=input[2];enclosing_child.tag=input[4];
        enclosing_child.next=0;enclosing_writer.node.next=(n&2) ? &enclosing_child : 0;
        enclosing_writer.value=old;enclosing_writer.guard=input[2]^input[4];
        word result=v_enclosing_record_update(&enclosing_writer.node,n);
        input[0]=result;input[1]=enclosing_writer.value;input[2]=old;
        input[3]=enclosing_writer.prefix[0];input[4]=enclosing_writer.prefix[1];input[5]=enclosing_writer.guard;
        return 0;
    }
    if (input[0]&16384) {
        word old=input[1],guard=input[2];
        union_record.data.page.flags=old;
        union_record.data.page.link=0;union_record.guard=guard;
        word result=v_common_union_dirty(&union_record);
        input[0]=result;input[1]=union_record.data.page.flags;
        input[2]=old;input[3]=union_record.guard;
        input[4]=union_record.data.page.link!=0;input[5]=old&16;
        return 0;
    }
    if (input[0]&8192) {
        word n=input[0],old=input[2];
        linked_flags.flags=(unsigned int)input[3];
        linked_writer.link=(n&2) ? &linked_flags : 0;
        linked_writer.value=old;
        word result=v_record_nested_read(&linked_writer,n,input[4]);
        input[0]=result;input[1]=linked_writer.value;input[2]=old;
        input[3]=linked_flags.flags;input[4]=n&3;input[5]=input[4]&2 ? linked_flags.flags : 0;
        return 0;
    }
    if (input[0]&4096) {
        word n=input[0],value=input[4];
        indexed.values[0]=input[1];indexed.values[1]=input[2];
        indexed.values[2]=input[3];indexed.values[3]=value;
        word first=v_bounded_record_outputs(&indexed,n,value);
        word second=v_bounded_byte_outputs(indexed.values,n,value);
        word old=v_bounded_record_atomic(&indexed,n);
        input[0]=first^second^old;input[1]=indexed.values[0];
        input[2]=indexed.values[1];input[3]=indexed.values[2];
        input[4]=indexed.values[3];input[5]=n&3;
        return 0;
    }
    if (input[0]&2048) {
        word n=input[0],value=input[4];
        memory[0]=input[1];memory[1]=input[2];
        memory[2]=input[3];memory[3]=value;
        word result=v_fixed_memory_outputs((unsigned char *)memory,n,value);
        input[0]=result;input[1]=memory[0];input[2]=memory[1];
        input[3]=memory[2];input[4]=memory[3];input[5]=n&3;
        return 0;
    }
    if (input[0]&1024) {
        word n=input[0],old_count=(unsigned int)input[1],old_value=input[2];
        record.count=old_count;record.value=old_value;
        word result=v_record_scalar_members(&record,n,input[4]);
        input[0]=result;input[1]=record.count;input[2]=record.value;
        input[3]=old_count;input[4]=old_value;input[5]=n&1;
        return 0;
    }
    if (input[0]&512) {
        word n=input[0],old=input[1],value=input[2];
        flags.low=old;flags.high=old>>3;
        flags.middle=old>>8;flags.tail=old>>16;
        word result=v_bitfield_outputs(&flags,n,value);
        input[0]=result;input[1]=flags.low;input[2]=flags.high;
        input[3]=flags.middle;input[4]=flags.tail;input[5]=n&1;
        return 0;
    }
    if (input[0]&256) {
        word n=input[0],value=input[2];
        array[4]=(unsigned int)input[1];
        word result=v_array_outputs(array,n,value);
        input[0]=result;input[1]=array[0];input[2]=array[2];
        input[3]=array[4];input[4]=n&1;input[5]=value;
        return 0;
    }
    if (input[0]&128) {
        unsigned int old_count=(unsigned int)input[1];
        word old_value=input[2], n=input[0];
        record.count=old_count;record.value=old_value;
        word result=v_record_forward(&record,n,input[4]);
        input[0]=result;input[1]=record.count;input[2]=record.value;
        input[3]=old_count;input[4]=n&1;input[5]=old_value;
        return 0;
    }
    if (input[0]&64) {
        narrow=(unsigned int)input[1];
        unsigned int sum=narrow+(unsigned int)input[2];
        unsigned int expected=(input[0]&1) ? sum : ~sum;
        word result=v_scalar_atomic(&narrow,(unsigned int)input[2],expected,(unsigned int)input[4]);
        input[1]=result>>32;input[2]=(unsigned int)result;
        input[3]=narrow;input[4]=expected;input[5]=(unsigned int)result==expected;
        return 0;
    }
    narrow=input[3];wide=input[4];update=input[1];conditional=input[2];
    v_scalar_outputs(&narrow,&wide,input[1],input[2]);
    word old=v_scalar_update(&update,input[0]);
    word written=v_scalar_forward(&conditional,input[0],input[1]);
    input[0]=written;input[1]=update;input[2]=old;
    input[3]=narrow;input[4]=wide;input[5]=conditional;
    return 0;
}
