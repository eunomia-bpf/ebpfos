"""The compiler emits standard relocations and refuses escaping layouts."""
from tools import toolchain
import json
import re
from pathlib import Path
import subprocess



def test_static_field_core(tmp_path):
    tool=toolchain.path('test-migrate-core_fields')
    common='''typedef unsigned long word;
struct unrelated { word *pointer; }; struct unrelated untouched;
word unrelated(void){return untouched.pointer!=0;}
'''
    def source(label,fields,extra='',triple='bpf',record='object'):
        path=tmp_path/(label+'.c')
        path.write_text(common+'struct '+record+' {'+fields+'};\nstruct '+record+' state={.value=5,.other=19};\n'
                        'word update(word x){__atomic_fetch_add(&state.value,x,__ATOMIC_SEQ_CST);return state.value+3*state.other;}\n'+extra)
        subprocess.run(['clang-18','-target',triple,'-O1','-g','-emit-llvm','-c',path,'-o',tmp_path/(label+'.bc')],check=True)
        return tmp_path/(label+'.bc')
    old=source('old','word value;word other;')
    new=source('new','word other;word value;')
    result=subprocess.run([tool, old, new, tmp_path / 'out.bc', tmp_path / 'report.json'], capture_output=True, text=True);assert result.returncode==0,result.stderr
    report=json.loads((tmp_path/'report.json').read_text())
    assert {row['field']for row in report['relocations']}=={'value','other'}
    # The real BPF backend must accept the intrinsic/type graph; KVM tests
    # exercise libbpf's live relocation and the resulting native aliases.
    subprocess.run(['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',tmp_path/'out.bc','-o',tmp_path/'out.o'],check=True)
    escaped=source('escaped','word other;word value;','struct object *escape(void){return &state;}\n')
    result=subprocess.run([tool, old, escaped, tmp_path / 'out.bc', tmp_path / 'report.json'], capture_output=True, text=True);assert result.returncode and 'escaping' in result.stderr
    widened=source('changed','word other;unsigned value;')
    result=subprocess.run([tool, old, widened, tmp_path / 'out.bc', tmp_path / 'report.json'], capture_output=True, text=True);assert result.returncode and 'migration' in result.stderr

    # A conservative original alignment reaches the real Native backend.
    native_old=source('native-old','word value;word other;',triple='x86_64-unknown-linux-gnu')
    native_new=source('native-new','word other;word value;',triple='x86_64-unknown-linux-gnu',record='renamed_object',extra='word independent(struct renamed_object *p){struct renamed_object local={.value=13,.other=17};asm volatile("" : : "r"(&local) : "memory");return p->value+local.other;}')
    text=subprocess.check_output(['llvm-dis-18',native_old,'-o','-'],text=True)
    line=next(line for line in text.splitlines() if line.startswith('@state ='))
    lowered=re.sub(r'align \d+','align 1',line);assert lowered!=line
    original=tmp_path/'native-low-alignment.ll';original.write_text(text.replace(line,lowered))
    # Keep two distinct debug expressions for the same physical allocation.
    def repeated_description(input_path,label):
        text=Path(input_path).read_text() if str(input_path).endswith('.ll') else subprocess.check_output(['llvm-dis-18',input_path,'-o','-'],text=True)
        declaration=next(line for line in text.splitlines() if line.startswith('@state ='))
        ident=re.search(r'!dbg !(\d+)',declaration)[1]
        expression=next(line for line in text.splitlines() if line.startswith('!'+ident+' = '))
        index=max(int(value) for value in re.findall(r'^!(\d+) =',text,re.M))+1
        duplicate=expression.replace('!'+ident+' = ','!'+str(index)+' = ',1).replace('!DIExpression()','!DIExpression(DW_OP_plus_uconst, 0)')
        target=tmp_path/(label+'.ll');target.write_text(text.replace(declaration,declaration+', !dbg !'+str(index))+'\n'+duplicate+'\n')
        return target
    original=repeated_description(original,'old-repeated-debug')
    native_new=repeated_description(native_new,'new-repeated-debug')
    output=tmp_path/'native-layout.bc'
    subprocess.run([tool,original,native_new,output,tmp_path/'native-layout.json'],check=True)
    emitted=subprocess.check_output(['llvm-dis-18',output,'-o','-'],text=True)
    assert any('atomicrmw' in line and 'align 1' in line for line in emitted.splitlines())
    main=tmp_path/'native-main.c'
    main.write_text('typedef unsigned long word;struct object {word value,other;};struct object state={5,19};word update(word);struct current {word other,value;};word independent(struct current*);int main(void){struct current value={29,23};return update(7)!=69 || state.value!=12 || state.other!=19 || independent(&value)!=40;}')
    executable=tmp_path/'native-check'
    subprocess.run(['clang-18',output,main,'-latomic','-o',executable],check=True)
    subprocess.run([executable],check=True)

    side=toolchain.path('test-migrate-object_fields')
    for label,fields,read in [('side-old','word padding,value;','p->value'),('side-new','word padding,value,extra;float fraction;int *marker;','p->value+p->extra+(word)(p->fraction*4)+(p->marker?*p->marker:0)')]:
        text='typedef unsigned long word;struct stable {word value;};struct stable unchanged;struct state;struct owner {struct state *data;};struct state {'+fields+'};word entry(struct owner *o){struct state *p=o->data;return '+read+';}int initialize(void){return 17;}'
        if label=='side-new':text+='word independent_value(struct state *p){struct state local={2,7,19};asm volatile("" : : "r"(&local) : "memory");return p->value+p->extra+local.value+local.extra;}'
        path=tmp_path/(label+'.c');path.write_text(text)
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',path,'-o',tmp_path/(label+'.bc')],check=True)
    emitted=tmp_path/'side.bc';report=tmp_path/'side.json'
    subprocess.run([side,tmp_path/'side-old.bc',tmp_path/'side-new.bc',emitted,report,'owner','data','state','initialize','extra=3','extra=0x1000000000000002a','fraction=0x3f800000','marker=0','unused=99'],check=True)
    initializer=json.loads(report.read_text())['initializer'];assert initializer!='initialize'
    main=tmp_path/'side-main.c'
    main.write_text('typedef unsigned long word;struct owner {void *data;};struct old {word padding,value;};struct full {word padding,value,extra;float fraction;int *marker;};struct view {void *original;word extra;float fraction;int *marker;};word entry(struct owner*);word independent_value(struct full*);int initialize(void);int generated(void*,void*,void*) __asm__("'+initializer+'");int main(void){struct old old={11,7};struct view view={0};struct full full={1,5,123};struct owner owner={&view};if(independent_value(&full)!=154)return 2;return generated(&old,&view,0)!=0 || entry(&owner)!=53 || initialize()!=17 || view.extra!=42 || view.fraction!=1.0f || view.marker!=0;}')
    executable=tmp_path/'side-check'
    subprocess.run(['clang-18',emitted,main,'-o',executable],check=True);subprocess.run([executable],check=True)

    # Whole typed fields retain their ordinary LLVM operations; floating
    # loads/stores and pointer stores need no separate admission whitelist.
    for label,fields in [('typed-old','float value;double other;int *pointer;'),('typed-new','int *pointer;double other;float value;')]:
        path=tmp_path/(label+'.c')
        path.write_text('struct typed {'+fields+'};struct typed state={.value=1.25f,.other=2.5,.pointer=0};float typed_update(float x,int *p){state.value+=x;state.pointer=p;return state.value+(float)state.other;}')
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',path,'-o',tmp_path/(label+'.bc')],check=True)
    output=tmp_path/'typed-layout.bc'
    subprocess.run([tool,tmp_path/'typed-old.bc',tmp_path/'typed-new.bc',output,tmp_path/'typed-layout.json'],check=True)
    main=tmp_path/'typed-main.c'
    main.write_text('struct typed {float value;double other;int *pointer;};struct typed state={1.25f,2.5,0};float typed_update(float,int*);int main(void){int next=7;return typed_update(3.5f,&next)!=7.25f || state.value!=4.75f || state.other!=2.5 || state.pointer!=&next;}')
    executable=tmp_path/'typed-check';subprocess.run(['clang-18',output,main,'-o',executable],check=True);subprocess.run([executable],check=True)

    # Anonymous aggregates are distinct retained fields even though DWARF
    # spells both names as empty. Their storage moves with the scalar fields.
    anonymous='union {word first,first_alias;};union {word second,second_alias;};'
    for label,fields in [('anonymous-old',anonymous+'word value,other;'),
                         ('anonymous-new','word other;'+anonymous+'word value;')]:
        path=tmp_path/(label+'.c')
        path.write_text('typedef unsigned long word;struct object {'+fields+'};'
            'struct object state={.value=5,.other=19};'
            'word anonymous_update(word x){state.value+=x;return state.value+3*state.other;}')
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',path,'-o',tmp_path/(label+'.bc')],check=True)
    output=tmp_path/'anonymous-layout.bc'
    subprocess.run([tool,tmp_path/'anonymous-old.bc',tmp_path/'anonymous-new.bc',output,tmp_path/'anonymous-layout.json'],check=True)
    main=tmp_path/'anonymous-main.c'
    main.write_text('typedef unsigned long word;struct object {'+anonymous+'word value,other;};'
        'struct object state={.first=101,.second=202,.value=5,.other=19};'
        'word anonymous_update(word);int main(void){return anonymous_update(7)!=69 || '
        'state.value!=12 || state.other!=19 || state.first!=101 || state.second!=202;}')
    executable=tmp_path/'anonymous-check'
    subprocess.run(['clang-18',output,main,'-o',executable],check=True);subprocess.run([executable],check=True)
    classifier=toolchain.path('layout-types')
    report=tmp_path/'anonymous-types.json'
    subprocess.run([classifier,tmp_path/'anonymous-old.bc',tmp_path/'anonymous-new.bc',report,'object=object'],check=True)
    description=json.loads(report.read_text())['types'][0]
    assert description['strategy']=='core'
    assert all(row['kind']=='retained' and row['same_source_representation']
               for row in description['field_changes'])
    # Changing the first anonymous field must remain visible when a later
    # anonymous field retains its representation and its empty DWARF name.
    changed=tmp_path/'anonymous-changed.c'
    changed.write_text('typedef unsigned long word;struct object {'
        'union {unsigned __int128 first,first_alias;};'
        'union {word second,second_alias;};word value,other;};struct object state;')
    subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',changed,'-o',tmp_path/'anonymous-changed.bc'],check=True)
    subprocess.run([classifier,tmp_path/'anonymous-old.bc',tmp_path/'anonymous-changed.bc',report,'object=object'],check=True)
    description=json.loads(report.read_text())['types'][0]
    assert description['strategy']=='epoch'
    changed=[row for row in description['field_changes'] if row.get('same_source_representation') is False]
    assert len(changed)==1 and 'first' in changed[0]['field']
    # The owner-slot lowering above already executes typed additions. Route
    # those actual source layouts to it rather than an integer-only prefilter.
    subprocess.run([classifier,tmp_path/'side-old.bc',tmp_path/'side-new.bc',report,'state=state'],check=True)
    description=json.loads(report.read_text())['types'][0]
    assert description['strategy']=='side'
    assert {row['field'] for row in description['field_changes'] if row['kind']=='added'}=={'extra','fraction','marker'}
    from runtime.link.component_version import ComponentVersion
    object_tool=toolchain.path('object-fields')
    # Native ABI projection may leave only byte addresses and Source member
    # metadata. Recover an added aggregate without a full record IR type.
    for label,fields,body in [
            ('old','word padding,value;','return p->value;'),
            ('new','word padding;struct counters added;word value;',
             'p->added.counts[1]+=3;p->added.marker+=2;p->value+=7;return p->added.counts[1]+p->added.marker+p->value;')]:
        path=tmp_path/('erased-'+label+'.c')
        path.write_text('typedef unsigned long word;struct counters{word counts[2];unsigned marker;};'
            'struct state{'+fields+'};word erased(struct state *p){'+body+'}')
        ir=tmp_path/('erased-'+label+'.bc')
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',path,'-o',ir],check=True)
        if label=='new':
            text=subprocess.check_output(['llvm-dis-18',ir,'-o','-'],text=True)
            def byte_address(match):
                indices=tuple(map(int,re.findall(r'i(?:32|64) (-?\d+)',match[2])))[1:]
                offset={(1,0,1):16,(1,1):24,(2,):32}[indices]
                return 'getelementptr i8, ptr '+match[1]+', i64 '+str(offset)
            text=re.sub(r'getelementptr inbounds %struct.state, ptr (%\d+)((?:, i(?:32|64) -?\d+)+)',
                byte_address,text)
            erased=tmp_path/'erased-new.ll';erased.write_text(text)
            subprocess.run(['llvm-as-18',erased,'-o',ir],check=True)
    detail=ComponentVersion.prepare_object_fields(tmp_path/'erased-old.bc',tmp_path/'erased-new.bc',
        state='state',initializer='erased_initialize',defaults={'added':(10<<64)|(5<<128)},
        lookup='erased_lookup',work=tmp_path/'erased-fields',tool=object_tool)
    assert detail['side_bytes']==32 and detail['storage']==[dict(bytes=24,field='added',offset=8)]
    main=tmp_path/'erased-main.c'
    main.write_text('typedef unsigned long word;struct original{word padding,value;};'
        'struct counters{word counts[2];unsigned marker;};struct view{void *original;struct counters added;};'
        'static struct view side;void *erased_lookup(void *p){return &side;}'
        'int erased_initialize(void*,void*,void*);word erased(void*);'
        'int main(void){struct original object={99,7};'
        'if(erased_initialize(&object,&side,0))return 1;'
        'if(erased(&object)!=34 || object.padding!=99 || object.value!=14)return 2;'
        'return side.original!=&object || side.added.counts[0]!=0 || side.added.counts[1]!=13 || side.added.marker!=7;}')
    executable=tmp_path/'erased-check'
    subprocess.run(['clang-18',detail['ir'],main,'-o',executable],check=True)
    subprocess.run([executable],check=True)
    import gzip
    from zipfile import ZipFile
    archived=tmp_path/'side-input.zip'
    with ZipFile(archived,'w')as saved:
        saved.writestr('candidate.bc.gz',gzip.compress((tmp_path/'side-new.bc').read_bytes()))
    prepared=ComponentVersion.prepare_layout_update([dict(component=dict(id='typed-owner'),
        original_ir=tmp_path/'side-old.bc',new_ir=dict(archive=str(archived),member='candidate.bc.gz'),types={'state':'state','stable':'stable'},
        object_fields={'state':dict(owner='owner',data_field='data',initializer='initialize',
                                   defaults={'extra':42,'fraction':0x3f800000,'marker':0}),
                       'stable':dict(initializer='unchanged_stable_initialize',defaults={})})],
        work=tmp_path/'routed-side',tools=object_tool.parent)
    assert prepared['status']=='prepared' and prepared['strategy']=='fields'
    routed=prepared['versions'][0]
    assert len(routed['object_fields'])==1
    generated=routed['object_fields'][0]['initializer']
    main=tmp_path/'routed-side-main.c'
    main.write_text((tmp_path/'side-main.c').read_text().replace('__asm__("'+initializer+'")','__asm__("'+generated+'")'))
    executable=tmp_path/'routed-side-check'
    subprocess.run(['clang-18',routed['ir'],main,'-o',executable],check=True)
    subprocess.run([executable],check=True)

    # A local variable can disappear while its typed owner-slot GEPs remain.
    # Keep the complete Source record/signatures, remove only value locations.
    for label in ('side-old','side-new'):
        source=tmp_path/(label+'.bc')
        if label=='side-old':
            # Its existing entry never read the slot; another original reader
            # supplies this record's unchanged physical representation.
            path=tmp_path/'side-old-without-entry-read.c'
            path.write_text((tmp_path/'side-old.c').read_text().replace('return p->value;','return 0;')+
                'struct state *original_state(struct owner *o){return o->data;}'
                'word original_reader(struct owner *o){return original_state(o)->value;}')
            source=tmp_path/'side-old-without-entry-read.bc'
            subprocess.run(['clang-18','-O0','-g','-emit-llvm','-c',path,'-o',source],check=True)
        text=subprocess.check_output(['llvm-dis-18',source,'-o','-'],text=True)
        text='\n'.join(line for line in text.splitlines() if not re.search(r'call void @llvm\.dbg\.(value|declare|assign)\(',line))+'\n'
        (tmp_path/(label+'-without-locals.ll')).write_text(text)
    prepared=ComponentVersion.prepare_layout_update([dict(component=dict(id='typed-owner-without-local'),
        original_ir=tmp_path/'side-old-without-locals.ll',new_ir=tmp_path/'side-new-without-locals.ll',types={'state':'state'},
        object_fields={'state':dict(owner='owner',data_field='data',initializer='initialize',
                                   defaults={'extra':42,'fraction':0x3f800000,'marker':0})})],
        work=tmp_path/'routed-side-without-locals',tools=object_tool.parent)
    assert prepared['status']=='prepared'
    routed=prepared['versions'][0];generated=routed['object_fields'][0]['initializer']
    main=tmp_path/'routed-side-without-locals-main.c'
    main.write_text((tmp_path/'side-main.c').read_text().replace('__asm__("'+initializer+'")','__asm__("'+generated+'")'))
    executable=tmp_path/'routed-side-without-locals-check'
    subprocess.run(['clang-18',routed['ir'],main,'-o',executable],check=True)
    subprocess.run([executable],check=True)

    # Interior atomic/scalar accesses stay within their retained field or
    # added aggregate, with the original object and side payload disjoint.
    types='typedef unsigned long word;struct empty {};struct flags {unsigned low,high;};struct stats {word count;struct {word total,latest;} nested;};'
    for label,fields,body in [
        ('aggregate-old','word padding;struct empty empty;word value;struct flags flags;','return p->value+p->flags.high;'),
        ('aggregate-new','word padding;struct stats stats;struct empty empty;word value;struct flags flags;',
         '__atomic_fetch_add(&p->stats.count,x,__ATOMIC_SEQ_CST);p->stats.nested.total+=p->value;'
         'p->flags.high+=2;p->stats.nested.latest^=p->flags.high;'
         'return p->stats.count+p->stats.nested.total+p->stats.nested.latest+p->value;')]:
        path=tmp_path/(label+'.c')
        path.write_text(types+'struct state {'+fields+'};struct owner {struct state *data;};'
            'word aggregate_entry(struct owner *o,word x){struct state *p=o->data;'+body+'}')
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',path,'-o',tmp_path/(label+'.bc')],check=True)
    prepared=ComponentVersion.prepare_layout_update([dict(component=dict(id='aggregate-owner'),
        original_ir=tmp_path/'aggregate-old.bc',new_ir=tmp_path/'aggregate-new.bc',types={'state':'state'},
        object_fields={'state':dict(owner='owner',data_field='data',initializer='aggregate_initialize',
                                   defaults={'stats':(9<<128)|(7<<64)|5})})],
        work=tmp_path/'aggregate-side',tools=object_tool.parent)
    assert prepared['status']=='prepared' and prepared['strategy']=='fields'
    routed=prepared['versions'][0];detail=routed['object_fields'][0]
    assert {row['field_offset'] for row in detail['accesses'] if row['field']=='stats'}=={0,8,16}
    assert any(row['field']=='flags' and row['field_offset']==4 and not row['side'] for row in detail['accesses'])
    main=tmp_path/'aggregate-main.c'
    main.write_text(types+'struct original {word padding;struct empty empty;word value;struct flags flags;};'
        'struct view {void *original;struct stats stats;};struct owner {void *data;};'
        'word aggregate_entry(struct owner*,word);int generated(void*,void*,void*) __asm__("'+detail['initializer']+'");'
        'int main(void){struct original original={.padding=99,.value=7,.flags={5,6}};struct view view={0};struct owner owner={&view};'
        'if(generated(&original,&view,0) || view.stats.count!=5 || view.stats.nested.total!=7 || view.stats.nested.latest!=9)return 1;'
        'return aggregate_entry(&owner,3)!=30 || original.padding!=99 || original.value!=7 || '
        'original.flags.low!=5 || original.flags.high!=8 || view.stats.count!=8 || view.stats.nested.total!=14 || view.stats.nested.latest!=1;}')
    executable=tmp_path/'aggregate-check'
    subprocess.run(['clang-18',routed['ir'],main,'-o',executable],check=True)
    subprocess.run([executable],check=True)

    # Both fused record/array GEPs and separate array GEPs keep the original
    # variable index and field address passed to an ordinary source callee.
    kinds=set()
    dynamic_types='typedef unsigned long word;struct slots {word retained[5];};'
    for mode in ('fused','separate'):
        for label,fields,body in [
            ('old','word padding;struct slots slots;word value;','return p->slots.retained[i]+p->value;'),
            ('new','word added[5];word padding;struct slots slots;word value;',
             'return dynamic_bump(&p->slots.retained[i])+dynamic_bump(&p->added[i])+p->value;')]:
            path=tmp_path/(mode+'-dynamic-'+label+'.c')
            path.write_text(dynamic_types+'struct state {'+fields+'};struct owner {struct state *volatile data;};'
                '__attribute__((noinline)) word dynamic_bump(word *p){*p+=3;return *p;}'
                'word dynamic_entry(struct owner *o,unsigned i){struct state *p=o->data;'+body+'}'+
                ('word dynamic_first(struct owner *o){return o->data->added[0];}'
                 'word dynamic_constant(struct owner *o){struct state *p=o->data;'
                 'return dynamic_bump(&p->value)+dynamic_bump(&p->slots.retained[1]);}'
                 'word dynamic_field_choice(struct owner *o,int pick){struct state *p=o->data;'
                 'word *q;if(pick)q=&p->slots.retained[2];else q=&p->added[2];*q+=4;return *q;}'
                 'word dynamic_choose(struct owner *o,struct owner *other,int pick,unsigned i){'
                 'struct state *a=o->data,*b=other->data;struct state *p=pick?a:b;'
                 'return p->value+p->slots.retained[i]+p->added[i];}' if label=='new' else ''))
            output=tmp_path/(mode+'-dynamic-'+label+'.bc')
            command=['clang-18','-O0','-Xclang','-disable-O0-optnone'] if mode=='separate' and label=='new' else ['clang-18','-O1']
            subprocess.run([*command,'-g','-emit-llvm','-c',path,'-o',output],check=True)
            if mode=='separate' and label=='new':
                promoted=tmp_path/(mode+'-dynamic-promoted.bc')
                subprocess.run(['opt-18','-passes=mem2reg',output,'-o',promoted],check=True)
                output=promoted
            if mode=='fused' and label=='new':
                # InstCombine normally separates these two legal LLVM forms.
                # Construct the equivalent typed form in the test input so
                # both address paths execute, rather than assuming -O1 fuses it.
                text=subprocess.check_output(['llvm-dis-18',output,'-o','-'],text=True)
                root=re.search(r'(%\d+) = load (?:volatile )?ptr,',text)[1]
                anchor=re.search(r'(%\d+) = getelementptr inbounds %struct.state, ptr '+re.escape(root)+r', i64 0, i32 2',text)[1]
                for base,indices in [(anchor,'i32 2, i32 0'),(root,'i32 0')]:
                    text,count=re.subn(r'getelementptr inbounds \[5 x i64\], ptr '+re.escape(base)+r', i64 0, i64 (%\d+)',
                        r'getelementptr inbounds %struct.state, ptr '+root+', i64 0, '+indices+r', i64 \1',text)
                    assert count==1
                output=tmp_path/'fused-dynamic-new.ll';output.write_text(text)
        prepared=ComponentVersion.prepare_layout_update([dict(component=dict(id=mode+'-dynamic-owner'),
            original_ir=tmp_path/(mode+'-dynamic-old.bc'),new_ir=output,types={'state':'state'},
            object_fields={'state':dict(owner='owner',data_field='data',initializer='dynamic_initialize',
                defaults={'added':sum((10+i)<<(64*i) for i in range(5))})})],
            work=tmp_path/(mode+'-dynamic-side'),tools=object_tool.parent)
        assert prepared['status']=='prepared' and prepared['strategy']=='fields'
        routed=prepared['versions'][0];detail=routed['object_fields'][0]
        kinds.update(row['address_kind'] for row in detail['accesses'])
        main=tmp_path/(mode+'-dynamic-main.c')
        main.write_text(dynamic_types+'struct original {word padding;struct slots slots;word value;};'
            'struct view {void *original;word added[5];};struct owner {void *data;};'
            'word dynamic_entry(struct owner*,unsigned);word dynamic_first(struct owner*);'
            'word dynamic_constant(struct owner*);'
            'word dynamic_field_choice(struct owner*,int);'
            'word dynamic_choose(struct owner*,struct owner*,int,unsigned);int generated(void*,void*,void*) __asm__("'+detail['initializer']+'");'
            'int main(void){struct original original={99,{{7,8,9,10,11}},7};struct view view={0};struct owner owner={&view};'
            'if(generated(&original,&view,0) || dynamic_first(&owner)!=10)return 1;'
            'for(unsigned round=1;round<=2;++round)for(unsigned i=0;i<5;++i)'
            'if(dynamic_entry(&owner,i)!=24+2*i+6*round || original.slots.retained[i]!=7+i+3*round || view.added[i]!=10+i+3*round)return 2;'
            'struct original second={199,{{40,41,42,43,44}},17};struct view other={0};struct owner alternate={&other};'
            'if(generated(&second,&other,0))return 3;for(unsigned i=0;i<5;++i)other.added[i]=60+i;'
            'for(unsigned i=0;i<5;++i)if(dynamic_choose(&owner,&alternate,1,i)!=36+2*i || '
            'dynamic_choose(&owner,&alternate,0,i)!=117+2*i)return 4;'
            'if(dynamic_constant(&owner)!=27 || original.slots.retained[1]!=17)return 5;'
            'if(dynamic_field_choice(&owner,1)!=19 || dynamic_field_choice(&owner,0)!=22 || '
            'original.slots.retained[2]!=19 || view.added[2]!=22)return 6;'
            'return original.padding!=99 || original.value!=10;}')
        executable=tmp_path/(mode+'-dynamic-check')
        subprocess.run(['clang-18',routed['ir'],main,'-o',executable],check=True)
        subprocess.run([executable],check=True)
    assert {1,2,3}<=kinds

    # Object-keyed additions retain the Native pointer across owner slots,
    # independent callers, a whole-record call chain and returned aliases.
    for label,fields,addition in [('old','word padding,value;',''),
                                  ('new','word padding,added,value;','p->added+=3*n;')]:
        path=tmp_path/('key-'+label+'.c')
        path.write_text('typedef unsigned long word;struct state {'+fields+'};struct owner {struct state *volatile data;};'
            '__attribute__((noinline)) word key_read(struct state *p){return p->value;}'
            '__attribute__((noinline)) struct state *key_identity(struct state *p){return p;}'
            'void key_publish(struct owner *o,struct state *p){o->data=p;}'
            'int key_same(struct state *a,struct state *b){return a==b;}'
            'word key_address(struct state *p){return (word)p;}'
            '__attribute__((noinline)) word key_step(struct state *p,word n){p->value+=n;'+addition+
            ('return p->value+p->added;}' if label=='new' else 'return p->value;}')+
            '__attribute__((noinline)) word key_chain(struct state *p,word n){return key_step(p,n);}'
            'void *key_allocate_native(void);word key_factory(word n){struct state *p=key_allocate_native();return key_step(p,n)+p->value;}'
            'word key_from_member(word *member){struct state *p=(struct state*)((char*)member-__builtin_offsetof(struct state,value));'
            'p->value+=2;return p->padding+p->value'+('+p->added;}' if label=='new' else ';}')+
            'struct state *key_parent(word *member){struct state *p=(struct state*)((char*)member-__builtin_offsetof(struct state,value));return p;}'
            'word key_owner(struct owner *o,word n){return key_chain(o->data,n);}')
        path.write_text(path.read_text()+'word key_owner_read(struct owner *o){struct state *p=o->data;return p->value;}'
            'word key_indirect_owner_read(struct owner *a,struct owner *b,int pick){struct state *p=a->data,*q=b->data;return (pick?p:q)->value;}')
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',path,'-o',tmp_path/('key-'+label+'.bc')],check=True)
        text=subprocess.check_output(['llvm-dis-18',tmp_path/('key-'+label+'.bc'),'-o','-'],text=True)
        for name in ['key_indirect_owner_read','key_from_member','key_parent']:
            body=re.search(r'^define[^\n]*@'+name+r'\([^\n]*\n.*?^}',text,re.M|re.S)[0]
            redacted=re.sub(r'^.*@llvm.dbg.value\(.*\n','',body,flags=re.M)
            text=text.replace(body,redacted)
        no_locals=tmp_path/('key-'+label+'-without-choice-locals.ll');no_locals.write_text(text)
        subprocess.run(['llvm-as-18',no_locals,'-o',tmp_path/('key-'+label+'.bc')],check=True)
    prepared=ComponentVersion.prepare_layout_update([dict(component=dict(id='object-keyed-owner'),
        original_ir=tmp_path/'key-old.bc',new_ir=tmp_path/'key-new.bc',types={'state':'state'},
        object_fields={'state':dict(initializer='key_initialize',
            defaults={'added':5},lookup='key_lookup')})],work=tmp_path/'key-side',tools=object_tool.parent)
    assert prepared['status']=='prepared'
    routed=prepared['versions'][0];detail=routed['object_fields'][0]
    assert detail['addressing']=='object-keyed' and detail['lookup']=='key_lookup'
    emitted=subprocess.check_output(['llvm-dis-18',routed['ir'],'-o','-'],text=True)
    for name in ('key_read','key_identity','key_chain','key_owner'):
        body=re.search(r'^define[^\n]*@'+name+r'\([^\n]*\).*?^}',emitted,re.M|re.S)[0]
        assert '@key_lookup(' not in body
    assert any(row['function']=='key_step' and row['side'] for row in detail['accesses'])
    assert any(row['function']=='key_from_member' and row['source_origin']==16 for row in detail['accesses'])
    assert any(row['function']=='key_parent' and row['field']=='$object' for row in detail['accesses'])
    chain=next(line for line in emitted.splitlines() if line.startswith('define') and '@key_chain(' in line)
    attribute=re.search(r'#(\d+)',chain)[1]
    attributes=re.search(r'^attributes #'+attribute+r' = \{([^\n]*)',emitted,re.M)[1]
    assert 'nofree' not in attributes and 'nosync' not in attributes and 'memory(argmem:' not in attributes
    unsupported=ComponentVersion.prepare_layout_update([dict(component=dict(id='cached-whole-call'),
        original_ir=tmp_path/'key-old.bc',new_ir=tmp_path/'key-new.bc',types={'state':'state'},
        object_fields={'state':dict(owner='owner',data_field='data',initializer='key_initialize',defaults={'added':5})})],
        work=tmp_path/'key-without-lookup',tools=object_tool.parent)
    assert unsupported['status']=='unsupported' and unsupported['attempts']
    main=tmp_path/'key-main.c'
    main.write_text('typedef unsigned long word;struct original {word padding,value;};struct owner {void *data;};'
        'struct view {void *original;word added;};struct slot {void *key;struct view data;int live;};'
        'static struct slot slots[2];static unsigned lookups,constructors;'
        'static struct original *supplied;void *key_allocate_native(void){return supplied;}'
        'int generated(void*,void*,void*) __asm__("'+detail['initializer']+'");'
        'void *key_lookup(void *key){++lookups;for(unsigned i=0;i<2;++i)if(slots[i].live&&slots[i].key==key)return &slots[i].data;'
        'for(unsigned i=0;i<2;++i)if(!slots[i].live){if(generated(key,&slots[i].data,0))return 0;'
        'slots[i].key=key;slots[i].live=1;++constructors;return &slots[i].data;}return 0;}'
        'word key_read(struct original*);void *key_identity(struct original*);word key_step(struct original*,word);word key_owner(struct owner*,word);'
        'word key_owner_read(struct owner*);'
        'word key_indirect_owner_read(struct owner*,struct owner*,int);'
        'word key_from_member(word*);void *key_parent(word*);'
        'void key_publish(struct owner*,struct original*);int key_same(struct original*,struct original*);word key_address(struct original*);'
        'word key_factory(word);'
        'int main(void){struct original a={99,7},b={199,17};struct owner owner={&a},other={&b};'
        'if(key_read(&a)!=7 || key_owner_read(&owner)!=7 || key_identity(&a)!=&a || lookups || owner.data!=&a)return 1;'
        'if(key_indirect_owner_read(&owner,&other,1)!=7 || key_indirect_owner_read(&owner,&other,0)!=17 || lookups)return 8;'
        'if(key_step(&a,2)!=20 || key_owner(&owner,3)!=32 || key_owner(&other,4)!=38 || constructors!=2)return 2;'
        'unsigned before=lookups;if(key_read(&a)!=12 || key_identity(&b)!=&b || lookups!=before)return 3;'
        'slots[0].live=0;if(key_owner(&owner,1)!=21 || constructors!=3)return 4;'
        'if(key_from_member(&a.value)!=122 || key_parent(&a.value)!=&a || constructors!=3)return 5;'
        'struct owner published={0};key_publish(&published,&a);unsigned count=lookups;'
        'if(published.data!=&a || !key_same(&a,&a) || key_same(&a,&b) || key_address(&a)!=(word)&a || lookups!=count)return 6;'
        'supplied=&a;if(key_factory(2)!=48 || constructors!=3)return 7;'
        'return owner.data!=&a || other.data!=&b || a.padding!=99 || b.padding!=199 || a.value!=17 || b.value!=21;}')
    executable=tmp_path/'key-check'
    optimized=tmp_path/'key-optimized.bc'
    subprocess.run(['opt-18','-passes=default<O2>',routed['ir'],'-o',optimized],check=True)
    subprocess.run(['clang-18',optimized,main,'-o',executable],check=True)
    subprocess.run([executable],check=True)

    # Emit the actual object-keyed hash service for the BPF backend. Its
    # original objects live in a separate map with the unchanged layout.
    for label,delta,addition in [('old',2,False),('first',2,True),('next',3,True)]:
        path=tmp_path/('service-'+label+'.c')
        path.write_text('typedef unsigned long word;struct original {word padding,value;};'
            'struct state {word padding;'+('word added;' if addition else '')+'word value;};'
            'struct {int (*type)[2];int (*max_entries)[2];unsigned *key;struct original *value;} originals __attribute__((section(".maps"),used));'
            'static void *(*find)(void*,const void*)=(void*)1;'
            '__attribute__((noinline)) word service_step(struct state *p){p->value+='+str(delta)+';'+
            ('p->added+='+str(3*delta)+';return p->value+p->added;}' if addition else 'return p->value;}')+
            '__attribute__((noinline)) static word service_from_member(word *member){return service_step((struct state*)((char*)member-__builtin_offsetof(struct state,value)));}'
            '__attribute__((section("socket"),used)) int probe(void *ctx){unsigned key=0;struct state *p=find(&originals,&key);if(!p)return 0;return service_from_member(&p->value);}'
            '__attribute__((section("socket"),used)) int probe_second(void *ctx){unsigned key=1;struct state *p=find(&originals,&key);if(!p)return 0;return service_step(p);}'
            '__attribute__((noinline)) word release(void *p){return ((volatile struct original *)p)->padding;}'
            '__attribute__((section("socket"),used)) int forget(void *ctx){unsigned key=0;struct state *p=find(&originals,&key);if(!p)return 0;release(p);return 0;}'
            'char LICENSE[] __attribute__((section("license"),used))="GPL";')
        subprocess.run(['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',path,'-o',tmp_path/('service-'+label+'.bc')],check=True)
        if not addition:continue
        detail=ComponentVersion.prepare_object_fields(tmp_path/'service-old.bc',tmp_path/('service-'+label+'.bc'),
            state='state',initializer='service_initialize',defaults={'added':5},lookup='service_lookup',
            side_map='__side_objects_state',map_entries=4,releases={'release':0},work=tmp_path/('service-'+label),tool=object_tool)
        assert detail['map']=='__side_objects_state' and detail['forget']=='service_lookup_forget'
        assert detail['release_sites']==[dict(function='forget',release='release',argument=0)]
        optimized=tmp_path/('service-'+label+'-optimized.bc')
        subprocess.run(['opt-18','-passes=default<O2>',detail['ir'],'-o',optimized],check=True)
        obj=tmp_path/('service-'+label+'.o')
        subprocess.run(['llc-18','-march=bpf','-mcpu=v3','-filetype=obj','-stack-size-section',optimized,'-o',obj],check=True)
        from tools.aot.frames import frames
        (tmp_path/('service-'+label+'.frames.tsv')).write_text(''.join(
            f'{name}\t{size}\n' for name,size in frames(obj).items()))

    # Separate producer roots retain the same generated service definitions.
    # The normal LLVM linker must coalesce their shared map and helper bodies.
    helpers=[]
    for label in ['first','next']:
        path=tmp_path/('service-'+label+'-helpers.bc');helpers.append(path)
        subprocess.run(['llvm-extract-18','--recursive','--func=service_lookup',
            '--func=service_lookup_forget','--func=service_initialize','--glob=__side_objects_state',
            tmp_path/('service-'+label)/'object-fields.bc','-o',path],check=True)
    shared=tmp_path/'service-shared.bc'
    subprocess.run(['llvm-link-18',*helpers,'-o',shared],check=True)
    subprocess.run(['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',shared,
        '-o',tmp_path/'service-shared.o'],check=True)
    # Exercise the producer's own root extraction and component linker too:
    # both must preserve weak map storage and a private selected entry.
    import csv
    unit_tool=toolchain.path('units');link_tool=toolchain.path('linker')
    selected={'service_step','service_from_member','service_lookup',
              'service_lookup_forget','service_initialize'}
    units=tmp_path/'service-units'
    subprocess.run([unit_tool,'--input',tmp_path/'service-first/object-fields.bc',
        '--out',units,'--native-pointer-results','--select-function='+','.join(sorted(selected))],check=True)
    rows=[row for path in units.glob('functions-*.tsv')
          for row in csv.DictReader(path.open(),delimiter='\t')]
    assert selected<={row['function']for row in rows}
    index=tmp_path/'service-units.tsv'
    with index.open('w',newline='')as stream:
        writer=csv.writer(stream,delimiter='\t');writer.writerow(['function','unit'])
        writer.writerows((row['function'],str(units/(row['id']+'.bc')))for row in rows)
    members=tmp_path/'service-members.txt';members.write_text('\n'.join(sorted(selected))+'\n')
    composed=tmp_path/'service-composed.bc'
    subprocess.run([link_tool,'--units',index,'--compiled-units','--members',members,
        '--entry','service_from_member','--out',composed,'--graph',tmp_path/'service-calls.tsv'],check=True)
    text=subprocess.check_output(['llvm-dis-18',composed,'-o','-'],text=True)
    assert re.search(r'^@__side_objects_state = weak ',text,re.M)
    subprocess.run(['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',composed,
        '-o',tmp_path/'service-composed.o'],check=True)

    for label,fields in [('old','word value;word slots[5];'),('new','word slots[5];word value;')]:
        path=tmp_path/('dynamic-static-'+label+'.c')
        path.write_text('typedef unsigned long word;struct state {'+fields+'};'
            'struct state state={.value=7,.slots={10,11,12,13,14}};'
            'word dynamic_write(unsigned i){state.slots[i]+=3;return state.slots[i]+state.value;}'
            'word dynamic_read(unsigned i){return state.slots[i];}')
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',path,'-o',tmp_path/('dynamic-static-'+label+'.bc')],check=True)
    output=tmp_path/'dynamic-static-layout.bc'
    subprocess.run([tool,tmp_path/'dynamic-static-old.bc',tmp_path/'dynamic-static-new.bc',output,tmp_path/'dynamic-static.json'],check=True)
    emitted=subprocess.check_output(['llvm-dis-18',output,'-o','-'],text=True)
    read_definition=next(line for line in emitted.splitlines() if line.startswith('define') and '@dynamic_read(' in line)
    write_definition=next(line for line in emitted.splitlines() if line.startswith('define') and '@dynamic_write(' in line)
    assert '!ebpfos.side.writes' not in read_definition and '!ebpfos.side.writes' in write_definition
    main=tmp_path/'dynamic-static-main.c'
    main.write_text('typedef unsigned long word;struct state {word value,slots[5];};'
        'struct state state={7,{10,11,12,13,14}};word dynamic_write(unsigned);word dynamic_read(unsigned);'
        'int main(void){for(unsigned i=0;i<5;++i)if(dynamic_write(i)!=20+i || dynamic_read(i)!=13+i)return 1;return state.value!=7;}')
    executable=tmp_path/'dynamic-static-check'
    subprocess.run(['clang-18',output,main,'-o',executable],check=True)
    subprocess.run([executable],check=True)

    # A candidate's source declaration need not repeat Native TLS storage.
    # Preserve the actual original allocation's storage class in its import.
    for label,fields,storage in [('tls-old','word value,other;','__thread '),
                                 ('tls-new','word other,value;','')]:
        path=tmp_path/(label+'.c')
        path.write_text('typedef unsigned long word;struct object {'+fields+'};'+storage+
            'struct object state={.value=5,.other=19};word tls_update(word x){state.value+=x;return state.value+3*state.other;}')
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',path,'-o',tmp_path/(label+'.bc')],check=True)
    output=tmp_path/'tls-layout.bc'
    subprocess.run([tool,tmp_path/'tls-old.bc',tmp_path/'tls-new.bc',output,tmp_path/'tls-layout.json'],check=True)
    main=tmp_path/'tls-main.c'
    main.write_text('typedef unsigned long word;struct object {word value,other;};__thread struct object state={5,19};word tls_update(word);int main(void){return tls_update(7)!=69 || state.value!=12 || state.other!=19;}')
    executable=tmp_path/'tls-check';subprocess.run(['clang-18',output,main,'-o',executable],check=True);subprocess.run([executable],check=True)

    static=toolchain.path('test-migrate-static_roots')
    source_flow=tmp_path/'empty-source-flow.json'
    source_flow.write_text('{"source_flow":{"schema":99,"records":[],"storage":[]}}')
    output=tmp_path/'empty-static.bc';report=tmp_path/'empty-static.json'
    subprocess.run([static,native_old,source_flow,output,report],check=True)
    first=json.loads(report.read_text());assert first['source_flow_available'] and first['populations']==[]
    repeated=tmp_path/'repeated-static.bc';repeat_report=tmp_path/'repeated-static.json'
    subprocess.run([static,output,source_flow,repeated,repeat_report],check=True)
    second=json.loads(repeat_report.read_text())
    assert second['spans_symbol']!=first['spans_symbol']
    assert second['count_symbol']!=first['count_symbol']
    subprocess.run(['llc-18','-filetype=obj',repeated,'-o',tmp_path/'repeated-static.o'],check=True)
    source_flow.write_text('{}')
    subprocess.run([static,native_old,source_flow,output,report],check=True)
    assert json.loads(report.read_text())['source_flow_available'] is False
    narrow=tmp_path/'narrow-static.bc'
    subprocess.run(['clang-18','-target','i386-unknown-linux-gnu','-O1','-g','-emit-llvm','-c',tmp_path/'tls-old.c','-o',narrow],check=True)
    subprocess.run([static,narrow,source_flow,output,report],check=True)
    subprocess.run(['llc-18','-filetype=obj',output,'-o',tmp_path/'narrow-static.o'],check=True)
