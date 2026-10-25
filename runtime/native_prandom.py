"""Check native PRNG outputs and state against Linux selftests and a KVM baseline."""
import csv
import io

# lib/random32.c test1 and the first four GSL taus113 test2 vectors.
VECTORS = ((1,1,3484351685),(2,1,2623130059),(3,1,3125133893),(4,1,984847254),
           (931557656,959,2975593782),(1339693295,876,3887776532),
           (1545556285,961,1615538833),(601730776,723,1776162651))


def case(fields, generation, index):
    assert fields[0]=='prandom' and len(fields)==9
    values=list(map(int,fields[1:]))
    assert values[0]==index and 0<=index<8
    seed,iteration,expected=VECTORS[index]
    assert values[1:3]==[seed,iteration] and values[3]==expected^generation
    assert all(0<=value<=0xffffffff for value in values[4:])
    return values[4:]


def batch(fields, index):
    assert fields[0]=='prandom-batch' and len(fields)==6
    values=list(map(int,fields[1:]))
    assert values[0]==index and 0<=index<16
    assert all(0<=value<=0xffffffff for value in values[1:])
    return values[1:]


class PrandomReference:
    def __init__(self, text):
        rows=list(csv.reader(io.StringIO(text)))
        assert len(rows)==40
        self.states=[case(fields,0,i) for i,fields in enumerate(rows[:8])]
        states=[];totals=[]
        for i in range(16):
            states.append(batch(rows[8+2*i],i))
            fields=rows[9+2*i]
            assert len(fields)==6 and fields[:2]==['cost','prandom_u32_state']
            sample,count,ns,total=map(int,fields[2:])
            assert sample==i and count==65536 and ns>0 and 0<=total<=count*0xffffffff
            totals.append(total)
        assert all(state==states[0] for state in states)
        assert all(total==totals[0] for total in totals)
        self.batch_state=states[0];self.total=totals[0]

    def check_case(self, fields, generation, index):
        assert case(fields,generation,index)==self.states[index]

    def check_batch(self, fields, index):
        assert batch(fields,index)==self.batch_state
