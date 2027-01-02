// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Generic read-only address graph with volatile links and full barriers.
typedef unsigned long word;
struct node { struct node *volatile next; word value; };
static struct node head, tail;

#ifdef PRIVATE_POINTER_PROJECTION_CONTROL
struct read_group { const struct node *root; word unused; };
struct hidden_key;
static struct read_group group;
__attribute__((noinline)) static word v_projected_leaf(const struct read_group *g,
    word salt,const struct hidden_key *unused)
{
    const struct node *p=g->root;
    if (!p) return salt ^ 0x13579UL;
    const struct node *next=p->next;
    return p->value ^ (next ? next->value + salt : salt);
}
__attribute__((noinline)) static word v_projected_forward(const struct read_group *g,
    word salt,const struct hidden_key *unused)
{
    return v_projected_leaf(g,salt,unused);
}
__attribute__((noinline)) word v_projected_entry(const struct read_group *g,word salt)
{
    return v_projected_forward(g,salt,(void *)0);
}
#endif

#ifdef NUMERIC_ADDRESS_CONTROL
struct address_record { word prefix, member; };
static struct address_record address_records[8];
static word address_buckets[8];
__attribute__((noinline)) word v_numeric_address_hash(const struct address_record *p,
    const struct address_record *base,word salt)
{
    word bucket=((((word)p-(word)base)>>3)^salt)&7;
    return address_buckets[bucket] + (p==base);
}
__attribute__((noinline)) word v_numeric_address_member(const word *p,
    const struct address_record *base,const struct address_record *key)
{
    const unsigned char *owner=(const unsigned char *)p-
        __builtin_offsetof(struct address_record,member);
    return ((word)owner-(word)base) ^ (owner==(const unsigned char *)key);
}
#endif


#ifdef LENGTH_OBSERVATION_CONTROL
static unsigned char span_bytes[32], comparison_bytes[32];
__attribute__((noinline)) int v_read_length_compare(const unsigned char *a,
    const unsigned char *b,word length)
{
    length &= 31;
    while (length--) {
        int difference=(int)*a++-(int)*b++;
        if (difference) return difference;
    }
    return 0;
}
__attribute__((noinline)) const unsigned char *v_read_span_select(const unsigned char *p,
    const unsigned char *end,const unsigned char *other)
{
    word length=((word)end-(word)p)&31;
    return v_read_length_compare(p,other,length) ? end : p;
}
__attribute__((noinline)) word v_read_span_byte(const unsigned char *p) { return *p; }
#endif

#ifdef INTEGER_INPUT_READ_CONTROL
static word integer_words[8];
volatile word integer_input_bits;
#ifdef LOADED_WORD_READ_CONTROL
struct encoded_input { volatile word bits; };
__attribute__((noinline)) const word *v_loaded_word_lookup(word index)
{
    return (const word *)(integer_input_bits+(index&7)*sizeof(word));
}
__attribute__((noinline)) word v_read_loaded_word(const struct encoded_input *input)
{
    if (!input) return 0x13579UL;
    word bits=input->bits;
    if (bits&1) return *(const volatile word *)(bits&~7UL);
    return *v_loaded_word_lookup(bits>>3);
}
#endif
__attribute__((noinline)) word v_read_integer_word(word address,unsigned int offset)
{
    if (!address) return 0x13579UL;
    address=(address&~7UL)+(word)(offset&7)*sizeof(word);
    word value=*(const word *)address;
    unsigned short part=*(const unsigned short *)(address+((offset>>4)&3)*2);
    return value^(word)part;
}
__attribute__((noinline)) word v_read_integer_ordered(long address,unsigned int offset)
{
    __asm__ volatile("" : : : "memory");
    if (!address) return 0x2468UL;
    word bits=((word)address&~7UL)+(word)(offset&7)*sizeof(word);
    word value=*(const volatile unsigned int *)bits;
    value^=*(const volatile unsigned char *)(bits+((offset>>4)&7));
    __asm__ volatile("" : : : "memory");
    return value;
}
#endif

#ifdef GLOBAL_ADDRESS_WORD_CONTROL
static word global_words[8];
volatile word global_address_bits;
volatile long ordered_global_address_bits;
__attribute__((noinline)) word v_read_global_word(word selector)
{
    word address=global_address_bits;
    if (!address) return 0x13579UL;
    address=(address&~7UL)+(selector&7)*sizeof(word);
    word value=*(const word *)address;
    unsigned short part=*(const unsigned short *)(address+((selector>>4)&3)*2);
    return value^(word)part;
}
__attribute__((noinline)) word v_read_global_ordered(word selector)
{
    word address=(word)ordered_global_address_bits;
    __asm__ volatile("" : : : "memory");
    word value=address ? *(const volatile unsigned int *)
        ((address&~7UL)+(selector&7)*sizeof(word)) : 0x2468UL;
    return value+v_read_global_word(selector);
}
#endif

#ifdef ADDRESS_INDEX_READ_CONTROL
struct index_item { volatile word value; word guard; };
static struct index_item indexed[8];
__attribute__((noinline)) word v_read_index_leaf(const struct index_item *p,word selector,
    word salt,word second,word third,word base_bits)
{
    if (!p) return 0x13579UL;
    word rank=((word)p-base_bits)>>4;
    word offset=(rank^selector)&3;
    return p[-(long)offset].value ^ salt ^ (second+third);
}
__attribute__((noinline)) word v_read_index_forward(const struct index_item *p,word selector,
    word salt,word second,word third,word base_bits)
{
    word result=v_read_index_leaf(p,selector,salt,second,third,base_bits);
    return p ? result+p->guard : result;
}
#endif

#if defined(INCOMING_READ_RESULT_CONTROL) || defined(SCALAR_RETURNED_VIEW_CONTROL)
__attribute__((noinline)) const struct node *v_read_incoming_view(const struct node *p,word selector)
{
    if (!p) return (void *)0;
    return p->value & selector ? p : p->next;
}
__attribute__((noinline)) const unsigned char *v_read_member_view(const struct node *p,word selector)
{
    if (!p || p->value == ~selector) return (void *)0;
    return (const unsigned char *)&p->value + (selector & 7);
}
__attribute__((noinline)) word v_read_result_byte(const unsigned char *p)
{
    return p ? *p : 0x13579UL;
}
#endif


#ifdef SCALAR_RETURNED_VIEW_CONTROL
__attribute__((noinline)) word v_read_view_consumer(const struct node *p,word selector)
{
    const struct node *view=v_read_incoming_view(p,selector);
    const unsigned char *byte=v_read_member_view(view,selector >> 4);
    return (view ? view->value : 0x2468UL) ^ v_read_result_byte(byte);
}
__attribute__((noinline)) word v_read_view_forward(const struct node *p,word selector)
{
    return v_read_view_consumer(p,selector) + (p ? p->value : 0x13579UL);
}
#endif


#ifdef SCALAR_READ_CONTROL
struct scalar_record {
    volatile unsigned char byte;
    volatile unsigned short half;
    volatile unsigned int integer;
    volatile word whole;
    union { word whole; unsigned char bytes[8]; } choice;
    unsigned flag:7;
    int signed_flag:9;
};
__attribute__((noinline)) word v_read_scalar_record(const struct scalar_record *p,word selector)
{
    // Read only numeric fields from the exact source record, retaining widths,
    // union selection, signed bitfields and volatile observations.
    word result=p->byte + p->half + p->integer;
    result^=p->whole;
    result+=p->choice.bytes[selector & 7];
    return result ^ p->flag ^ (word)p->signed_flag;
}
__attribute__((noinline)) word v_read_scalar_optional(const struct scalar_record *p,word selector)
{
    return p ? v_read_scalar_record(p,selector) : 0x13579UL;
}
#endif

#ifdef SAVED_READ_CONTROL
struct cursor { word total; struct node *volatile node; };
__attribute__((noinline)) word v_read_cursor_bits(const struct cursor *p)
{
    return (word)p->node;
}
__attribute__((noinline)) word v_read_saved_cursor(struct cursor *p,word limit)
{
    for (word i=0;i<4 && i<limit;++i) {
        struct node *q=(struct node *)((word)p->node & ~7UL);
        // Keep the decoded cursor observable before reading its fields.
        p->node=q;
        if (!q) break;
        p->total+=q->value;
        p->node=q->next;
    }
    return p->total;
}
#ifdef SAVED_READ_FORWARD_CONTROL
#ifdef WRITER_READ_VIEW_CONTROL
__attribute__((noinline)) word v_read_cursor_view(const struct cursor *p)
{
    struct node *q=p->node;
    return p->total ^ (q ? q->value : 0x13579UL);
}
#endif
__attribute__((noinline)) struct node *v_read_saved_step(struct cursor *p)
{
    struct node *q=(struct node *)((word)p->node & ~7UL);
    p->node=q;
#ifdef WRITER_READ_VIEW_CONTROL
    // The same record remains writable when an ordinary reader consumes its
    // exact const view. Observe both a scalar field and the decoded link.
    p->total^=v_read_cursor_view(p);
#endif
    if (!q) return (void *)0;
    p->total+=q->value;
    struct node *next=q->next;
    p->node=next;
    return next;
}
__attribute__((noinline)) word v_read_saved_forward(struct cursor *p,word limit)
{
    word observed=0;
    for (word i=0;i<4 && i<limit;++i) {
        struct node *q=v_read_saved_step(p);
        q=(struct node *)((word)q & ~7UL);
        p->node=q;
        if (!q) break;
        observed^=q->value;
    }
    return p->total ^ observed;
}
#endif
#endif

#ifdef FORWARDED_READ_CONTROL
__attribute__((noinline)) word v_read_forwarded_leaf(word salt,const struct node *p)
{
    return *(const volatile word *)&p->value ^ salt;
}
__attribute__((noinline)) word v_read_scalar_forwarded(const struct node *p,word salt)
{
    return v_read_forwarded_leaf(salt,p) + p->value;
}
__attribute__((noinline)) word v_read_forwarded_chain(const struct node *p,word salt)
{
    const struct node *next=p->next;
    return next ? v_read_forwarded_leaf(salt,next) : p->value + salt;
}
#endif

#ifdef RETURNED_READ_CONTROL
__attribute__((noinline)) const struct node *v_return_read_chain(const struct node *p,
    word selector)
{
    const struct node *next = p->next;
    if (selector & 1) return next;
    return next ? next->next : (void *)0;
}
#endif

#ifdef CALLBACK_RESULT_CONTROL
typedef void callback_function(word);
typedef callback_function *callback;
struct callback_node { struct callback_node *volatile next; callback value; };
static struct callback_node callback_head, callback_tail;
__attribute__((noinline)) callback v_return_callback(const struct callback_node *p,
    word selector)
{
    if (!p) return (callback)0;
    const struct callback_node *next=p->next;
    return next && (selector & 1) ? next->value : p->value;
}
__attribute__((noinline)) callback v_return_callback_leaf(const struct callback_node *p)
{
    return p->value;
}
#endif

__attribute__((noinline)) word v_read_volatile_chain(const struct node *p)
{
    const struct node *next = p->next;
    return next ? next->value + p->value : p->value ^ 0x13579UL;
}

__attribute__((noinline)) word v_read_ordered_chain(const struct node *p)
{
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    const struct node *next = p->next;
    word value = next ? *(const volatile word *)&next->value : p->value;
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    return value;
}

__attribute__((noinline,optnone,section("syscall"))) int __v_scalar_driver(word *input)
{
    head.next = &tail;
    if (!(input[0] & 1))
        head.next = (void *)0;
    head.value = input[2];
    tail.next = (void *)0;
    tail.value = input[1];
#if defined(PRIVATE_POINTER_PROJECTION_CONTROL)
    group.root=input[0]&2 ? (void *)0 : &head;
    group.unused=input[4];
    input[2]=v_projected_entry(&group,input[3]);
    group.root=&tail;
    input[3]=v_projected_entry(&group,input[5]);
    input[4]=head.value;
    input[5]=tail.value;
#elif defined(NUMERIC_ADDRESS_CONTROL)
    for (word i=0;i<8;++i)address_buckets[i]=input[1]^(input[2]+i*17);
    word index=input[0]&7;
    const struct address_record *base=&address_records[0];
    const struct address_record *key=input[0]&8 ? &address_records[index] : base;
    input[2]=v_numeric_address_hash(&address_records[index],base,input[3]);
    input[3]=v_numeric_address_member(&address_records[index].member,base,key);
    input[4]=index;
    input[5]=key==base;
#elif defined(LENGTH_OBSERVATION_CONTROL)
    for (word i=0;i<32;++i) {
        span_bytes[i]=(input[1]+input[2]+i*17)&255;
        comparison_bytes[i]=span_bytes[i];
    }
    word length=input[0]&31;
    if (input[0]&32) comparison_bytes[(input[0]>>6)&31]^=input[3]|1;
    const unsigned char *view=v_read_span_select(span_bytes,span_bytes+length,comparison_bytes);
    input[2]=v_read_span_byte(view);
    input[3]=v_read_length_compare(span_bytes,comparison_bytes,length);
    input[4]=view==span_bytes;
    // The scalar differential runner records only this result word. Include
    // the byte read, comparison and chosen view as well as the loop length.
    input[5]=length ^ (input[2]<<8) ^ (input[3]<<16) ^ (input[4]<<60);
#elif defined(INTEGER_INPUT_READ_CONTROL)
    for (word i=0;i<8;++i)integer_words[i]=input[1]^(input[2]+i*0x1020304050607UL);
    integer_input_bits=(word)&integer_words[0];
    word base=integer_input_bits;
    word bits=input[0]&8 ? 0 : base | (input[0]&7);
#ifdef LOADED_WORD_READ_CONTROL
    struct encoded_input encoded={input[0]&1 ?
        (base+(input[0]&7)*sizeof(word))|1 : (input[0]&7)<<3};
    input[2]=v_read_loaded_word(input[0]&8 ? (void *)0 : &encoded);
    input[3]=v_read_integer_ordered((long)bits,(unsigned int)input[0]);
#else
    input[2]=v_read_integer_word(bits,(unsigned int)input[0]);
    input[3]=v_read_integer_ordered((long)bits,(unsigned int)input[0]);
#endif
    input[4]=bits ? integer_words[input[0]&7] : 0;
    input[5]=bits ? input[0]&7 : 0;
#elif defined(GLOBAL_ADDRESS_WORD_CONTROL)
    for (word i=0;i<8;++i)global_words[i]=input[1]^(input[2]+i*0x1020304050607UL);
    global_address_bits=(word)&global_words[0];
    word base=global_address_bits;
    word bits=input[0]&8 ? 0 : base | (input[0]&7);
    global_address_bits=bits;
    ordered_global_address_bits=(long)bits;
    input[2]=v_read_global_word(input[0]);
    input[3]=v_read_global_ordered(input[0]);
    input[4]=bits ? global_words[input[0]&7] : 0;
    input[5]=bits ? input[0]&7 : 0;
#elif defined(ADDRESS_INDEX_READ_CONTROL)
    for (word i=0;i<8;++i) {
        indexed[i].value=input[1]+i*0x1020304050607UL;
        indexed[i].guard=input[2]^i;
    }
    word start=3+(input[0]&4);
    const struct index_item *p=input[0]&8 ? (void *)0 : &indexed[start];
    word base_bits=(word)&indexed[0];
    word offset=((start^input[0])&3);
    input[2]=v_read_index_leaf(p,input[0],input[3],input[4],input[5],base_bits);
    input[3]=v_read_index_forward(p,input[0],input[3],input[4],input[5],base_bits);
    input[4]=p ? indexed[start-offset].value : 0;
    input[5]=p ? start-offset : 0;
#elif defined(SCALAR_RETURNED_VIEW_CONTROL)
    const struct node *p=input[0] & 8 ? (void *)0 : &head;
    input[2]=v_read_view_consumer(p,input[3]);
    input[3]=v_read_view_forward(p,input[4]);
    input[4]=head.value;
    input[5]=tail.value;
#elif defined(INCOMING_READ_RESULT_CONTROL)
    const struct node *view=v_read_incoming_view(input[0] & 8 ? (void *)0 : &head,input[3]);
    const unsigned char *byte=v_read_member_view(view,input[4]);
    input[2]=view!=(void *)0;
    input[3]=view ? v_read_volatile_chain(view) : 0x13579UL;
    input[4]=v_read_result_byte(byte);
    input[5]=(word)byte & 7;
#elif defined(SCALAR_READ_CONTROL)
    struct scalar_record state={.byte=input[1],.half=input[2],
        .integer=input[3],.whole=input[4],.choice.whole=input[5],
        .flag=input[0] >> 3,.signed_flag=(int)(input[3] & 511)-256};
    input[2]=v_read_scalar_record(&state,input[0]);
    input[3]=v_read_scalar_optional(input[0] & 8 ? (void *)0 : &state,input[0] >> 4);
    input[4]=state.whole;
    input[5]=((word)state.flag << 32) ^ (word)state.signed_flag;
#elif defined(SAVED_READ_CONTROL)
    struct cursor state={input[3],&head};
    if (input[0] & 8) state.node=(void *)0;
    // Obtain address bits through the same compiled field-reader export.
    word bits=v_read_cursor_bits(&state) | (input[0] & 7);
    state.node=(struct node *)bits;
#ifdef SAVED_READ_FORWARD_CONTROL
    input[2]=v_read_saved_forward(&state,(input[0] >> 4) & 3);
#else
    input[2]=v_read_saved_cursor(&state,(input[0] >> 4) & 3);
#endif
    input[3]=state.total;
    bits=v_read_cursor_bits(&state);
    input[4]=bits==0;
    input[5]=bits & 7;
#elif defined(FORWARDED_READ_CONTROL)
    input[2] = v_read_forwarded_chain(&head,input[3]);
    input[3] = v_read_forwarded_leaf(input[4],&tail);
    input[4] = head.value;
    input[5] = v_read_scalar_forwarded(&head,input[5]);
#elif defined(CALLBACK_RESULT_CONTROL)
    // Observe callback representations only. The values are input bits;
    // neither guest invokes them or treats the returned word as memory.
    callback_head.next=input[0] & 2 ? &callback_tail : (void *)0;
    callback_head.value=(callback)input[1];
    callback_tail.value=(callback)input[3];
    const struct callback_node *p=input[0] & 4 ? (void *)0 : &callback_head;
    input[2]=(word)v_return_callback(p,input[0]);
    input[3]=(word)v_return_callback_leaf(&callback_tail);
    input[4]=input[2]==0;
    input[5]=input[2]&7;
#elif defined(RETURNED_READ_CONTROL)
    if (input[0] & 2) tail.next = (struct node *)-5L;
    const struct node *next = v_return_read_chain(&head, input[0] >> 2);
    word bits = (word)next;
#ifdef RETURNED_READ_WRITE_CONTROL
    // Returning representation bits supplies no writable pointee capability.
    if (next && bits <= (word)-4096L) ((struct node *)next)->value = input[4];
#endif
    input[2] = next != (void *)0;
    input[3] = bits & 7;
    input[4] = bits > (word)-4096L;
    input[5] = input[2] * 17 + input[3] * 257 + input[4] * 4099;
#else
    input[2] = v_read_volatile_chain(&head);
    input[3] = v_read_ordered_chain(&head);
    input[4] = head.value;
#endif
    return 0;
}
