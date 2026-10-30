"""Copying operations must preserve native table equality and ordering."""
import json
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]


class OperationsTables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory(prefix='rt-table-use-', dir='/var/tmp')
        cls.work = Path(cls.scratch.name)
        cls.tool = cls.work/'operations-tables'
        flags = shlex.split(subprocess.check_output([
            'llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'core', 'irreader'], text=True))
        subprocess.run(['clang++-18', '-O2', ROOT/'tools/componentizer/operations_tables.cpp',
                        *flags, '-std=c++17', '-o', cls.tool], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    def analyze(self, observation, debug=False, native_export=False):
        source = self.work/'case.c'
        source.write_text('''
struct ops {int (*method)(void *);};
struct object {long flags; const struct ops *ops;};
int method(void *p) {return 3;}
const struct ops first = {.method=method};
const struct ops second = {.method=method};
void create(struct object *p, int select) {p->ops=select?&first:&second;}
int invoke(struct object *p) {return p->ops->method(p);}
''' + observation)
        if native_export:
            source.write_text(source.read_text().replace('const struct ops first', 'static const struct ops first')
                              .replace('const struct ops second = {.method=method};',
                                       'int other(void *p){return 4;} const struct ops second = {.method=other};'))
        ir = self.work/'case.bc'
        subprocess.run(['clang-18', '-O1', '-fno-inline', *(['-g', '-fstandalone-debug'] if debug or native_export else []),
                        '-emit-llvm', '-c', source, '-o', ir], check=True)
        extra=[]
        if native_export:
            source.write_text(source.read_text()+'\nextern typeof(first) __ebpfos_native_import_first __attribute__((alias("first")));\n')
            native=self.work/'native.bc'
            subprocess.run(['clang-18','-O1','-fno-inline','-g','-fstandalone-debug','-emit-llvm','-c',source,'-o',native],check=True)
            extra=['--native-ir',native]
        return {row['symbol']: row for row in json.loads(subprocess.check_output([self.tool, ir, *extra, 'ops']))['tables']}

    def test_original_export_retains_source_proof_and_actual_symbol(self):
        rows=self.analyze('',native_export=True)
        self.assertTrue(rows['first']['eligible'])
        self.assertEqual(rows['first']['native_symbol'],'__ebpfos_native_import_first')

    def test_original_export_does_not_waive_identity_refusal(self):
        rows=self.analyze('int bad(struct object *p){return p->ops==&first;}',native_export=True)
        self.assertFalse(rows['first']['eligible'])
        self.assertIn('table_address_comparison',rows['first']['barriers'])

    def test_linker_retention_does_not_observe_the_table_address(self):
        rows = self.analyze('static const struct ops kept __attribute__((used)) = {method};')
        self.assertTrue(rows['kept']['eligible'])

    def test_method_dispatch_keeps_both_tables_copyable(self):
        self.assertTrue(all(row['eligible'] for row in self.analyze('').values()))

    def test_inode_style_literal_identity_refuses_observed_table(self):
        rows = self.analyze('int bad(struct object *p) {return p->ops == &first;}')
        self.assertFalse(rows['first']['eligible'])
        self.assertTrue(rows['second']['eligible'])

    def test_scheduler_style_order_refuses_observed_table(self):
        rows = self.analyze('int above(struct object *p) {return p->ops < &first;}')
        self.assertIn('table_address_ordering', rows['first']['barriers'])
        self.assertFalse(rows['second']['eligible'])

    def test_equality_with_an_empty_literal_table_keeps_other_tables_copyable(self):
        rows = self.analyze('const struct ops empty = {}; int empty_kind(struct object *p) {return p->ops == &empty;}')
        self.assertTrue(all(row['eligible'] for row in rows.values()))

    def test_unknown_external_table_address_remains_refused(self):
        rows = self.analyze('extern const struct ops external; int kind(struct object *p) {return p->ops == &external;}')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_dynamic_identity_cannot_hide_behind_method_dispatch(self):
        rows = self.analyze('int same(struct object *a, struct object *b) {return a->ops == b->ops;}')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_null_test_preserves_native_meaning(self):
        self.assertTrue(all(row['eligible'] for row in self.analyze('int absent(struct object *p) {return !p->ops;}').values()))

    def test_external_pointer_consumer_is_not_assumed_to_dispatch(self):
        rows = self.analyze('extern void consume(const struct ops *); void escape(struct object *p) {consume(p->ops);}')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_local_constructor_argument_reaches_object_field(self):
        rows = self.analyze('''
static __attribute__((noinline)) void helper(struct object *p, const struct ops *ops) {p->ops=ops;}
void construct(struct object *p, int choose) {helper(p, choose?&first:&second);}
''')
        self.assertTrue(all(row['eligible'] for row in rows.values()))

    def test_local_dispatch_argument_keeps_tables_copyable(self):
        rows = self.analyze('''
static __attribute__((noinline)) int helper(const struct ops *ops, void *p) {return ops->method(p);}
int dispatch(struct object *p) {return helper(p->ops, p);}
''')
        self.assertTrue(all(row['eligible'] for row in rows.values()))

    def test_local_helper_identity_is_still_observed(self):
        rows = self.analyze('''
static __attribute__((noinline)) int helper(const struct ops *ops) {return ops == &first;}
int identify(struct object *p) {return helper(p->ops);}
''')
        self.assertFalse(rows['first']['eligible'])
        self.assertTrue(rows['second']['eligible'])

    def test_local_helper_external_escape_remains_refused(self):
        rows = self.analyze('''
extern void consume(const struct ops *);
static __attribute__((noinline)) void helper(const struct ops *ops) {consume(ops);}
void escape(struct object *p) {helper(p->ops);}
''')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_local_helper_return_remains_refused(self):
        rows = self.analyze('''
static __attribute__((noinline)) const struct ops *helper(const struct ops *ops, int choose) {return choose?ops:&first;}
const struct ops *escape(struct object *p, int choose) {return helper(p->ops, choose);}
''')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_externally_visible_helper_remains_refused(self):
        rows = self.analyze('''
__attribute__((noinline)) int helper(const struct ops *ops, void *p) {return ops->method(p);}
int dispatch(struct object *p) {return helper(p->ops, p);}
''')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def record(self, code):
        return self.analyze('''
struct entry {long tag; const struct ops *ops; long count;};
static const struct entry entries[] = {{1,&first,4},{2,&second,8}};
static __attribute__((noinline)) void construct(struct object *p, const struct entry *e) {p->ops=e->ops;}
''' + code)

    def test_constant_record_constructor_keeps_tables_copyable(self):
        rows = self.record('void make(struct object *p,unsigned i) {construct(p,&entries[i&1]);}')
        self.assertTrue(all(row['eligible'] for row in rows.values()))

    def test_record_callback_uses_its_actual_target(self):
        rows = self.record('''
typedef void (*callback_t)(struct object *,const struct entry *);
__attribute__((noinline)) void forward(callback_t callback,struct object *p,const struct entry *e) {callback(p,e);}
void make(struct object *p,unsigned i) {forward(construct,p,&entries[i&1]);}
''')
        self.assertTrue(all(row['eligible'] for row in rows.values()))

    def test_unknown_record_callback_stays_refused(self):
        rows = self.record('''
typedef void (*callback_t)(struct object *,const struct entry *);
__attribute__((noinline)) void forward(callback_t callback,struct object *p,const struct entry *e) {callback(p,e);}
void make(struct object *p,unsigned i,callback_t callback) {forward(callback,p,&entries[i&1]);}
''')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_callback_contexts_cannot_borrow_another_calls_target(self):
        rows = self.record('''
typedef void (*callback_t)(struct object *,const struct entry *);
__attribute__((noinline)) void forward(callback_t callback,struct object *p,const struct entry *e) {callback(p,e);}
void known(struct object *p,unsigned i) {forward(construct,p,&entries[i&1]);}
void unknown(struct object *p,unsigned i,callback_t callback) {forward(callback,p,&entries[i&1]);}
''')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_replaceable_record_helper_stays_refused(self):
        rows = self.record('''
__attribute__((weak,noinline)) void forward(struct object *p,const struct entry *e) {construct(p,e);}
void make(struct object *p,unsigned i) {forward(p,&entries[i&1]);}
''')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_opaque_record_consumer_stays_refused(self):
        rows = self.record('extern void consume(const struct entry *);void make(unsigned i) {consume(&entries[i&1]);}')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_record_cast_cannot_hide_an_opaque_table_consumer(self):
        rows = self.record('''
struct overlay {long tag; const struct ops *ops;};
extern void consume(const struct ops *);
static __attribute__((noinline)) void expose(const struct entry *e) {consume(((const struct overlay *)e)->ops);}
void make(unsigned i) {expose(&entries[i&1]);}
''')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_record_identity_stays_refused(self):
        rows = self.record('''
void make(struct object *p,unsigned i) {construct(p,&entries[i&1]);}
static __attribute__((noinline)) int compare(struct object *p,const struct entry *e) {return p->ops==e->ops;}
int same(struct object *p,unsigned i) {return compare(p,&entries[i&1]);}
''')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_whole_record_load_stays_refused(self):
        rows = self.record('struct entry copy(unsigned i) {return entries[i&1];}')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_returned_record_stays_refused(self):
        rows = self.record('const struct entry *escape(unsigned i) {return &entries[i&1];}')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_variable_byte_offset_stays_refused(self):
        rows = self.record('''
extern void consume(const struct ops *);
static __attribute__((noinline)) void expose(const struct entry *e,unsigned offset) {consume(*(const struct ops *const *)((const char *)e+offset));}
void make(unsigned i,unsigned offset) {expose(&entries[i&1],offset);}
''')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_partial_pointer_read_stays_refused(self):
        rows = self.record('''
static __attribute__((noinline)) unsigned char byte(const struct entry *e) {return *(const unsigned char *)&e->ops;}
unsigned char read_byte(unsigned i) {return byte(&entries[i&1]);}
''')
        self.assertTrue(all(not row['eligible'] for row in rows.values()))

    def test_visible_and_mutable_record_initializers_stay_refused(self):
        for declaration in ['const struct entry visible', 'static struct entry mutable']:
            with self.subTest(declaration=declaration):
                rows = self.analyze('struct entry {long tag;const struct ops *ops;};__attribute__((used)) '+declaration+'={1,&first};')
                self.assertFalse(rows['first']['eligible'])

    def test_nontrivial_debug_expression_does_not_invent_an_owner(self):
        code = '''
struct embedded {long flags; const struct ops *ops; long inode;};
long inode_value(struct embedded *p) {return p->inode;}
void inherit(long *inode, struct object *parent) {
 struct embedded *next = (void *)((char *)inode - __builtin_offsetof(struct embedded, inode));
 next->ops = parent->ops;
}
'''
        self.assertTrue(all(not row['eligible'] for row in self.analyze(code, debug=True).values()))
        self.assertTrue(all(not row['eligible'] for row in self.analyze(code).values()))


    def test_nested_storage_paths_follow_source_fields_at_initialized_offsets(self):
        source = self.work/'nested.c'
        source.write_text(r"""
typedef long (*method)(long);
long first(long x){return x+1;} long second(long x){return x+2;}
extern typeof(first) alias __attribute__((alias("first")));
struct leaf {method calls[2][2];};
struct holder {long flags;struct leaf embedded[2];};
const struct holder root[2] = {
 {11, {{{{first,second},{second,first}}},{{{second,first},{first,second}}}}},
 {22, {{{{second,first},{first,second}}},{{{first,second},{second,alias}}}}}
};
method bare = alias;
method callbacks[2] = {first,second};
union alternatives {method first;method second;};
union alternatives choice = {.second=second};
struct __attribute__((packed)) packed {char byte;method call;};
const struct packed packed = {7,first};
_Atomic(method) atomic_callback = first;
void *code_address = first;
""")
        ir=self.work/'nested.bc'
        subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',source,'-o',ir],check=True)
        rows={r['symbol']:r for r in json.loads(subprocess.check_output([self.tool,ir]))['tables']}
        assert rows['root']['bindings_complete']
        bindings={b['slot']:b['function'] for b in rows['root']['bindings']}
        assert bindings['[0].embedded[0].calls[0][1]']=='second'
        assert bindings['[1].embedded[1].calls[1][1]']=='first'
        assert rows['bare']['bindings']==[dict(slot='',function='first',bit_offset=0)]
        assert rows['callbacks']['bindings']==[dict(slot='[0]',function='first',bit_offset=0),dict(slot='[1]',function='second',bit_offset=64)]
        assert {b['slot'] for b in rows['choice']['bindings']}=={'first','second'}
        assert rows['packed']['bindings']==[dict(slot='call',function='first',bit_offset=8)]
        assert rows['atomic_callback']['bindings']==[dict(slot='',function='first',bit_offset=0)]
        assert rows['code_address']['bindings']==[]
        assert not rows['code_address']['bindings_complete']
        assert not any(n.startswith('llvm.') for n in rows)
