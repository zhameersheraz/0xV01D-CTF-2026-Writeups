import numpy as np, time, sys
from numba import njit
from elftools.elf.elffile import ELFFile
sys.setrecursionlimit(100000)

f=open('img/choir','rb'); e=ELFFile(f)
ro=e.get_section_by_name('.rodata'); d=ro.data(); base=ro['sh_addr']
TABLE=np.frombuffer(d[0x2040-base:0x2040-base+79*2048], dtype=np.uint8).copy()
ALPHA=d[0x2021-base:0x2021-base+8].decode()
N=79

IDX=np.zeros((N*65,32),dtype=np.int32); CNT=np.zeros(N*65,dtype=np.int32)
for b in range(N):
    blk=TABLE[b*2048:(b+1)*2048]
    for i,v in enumerate(blk):
        if v:
            key=b*65+int(v); c=CNT[key]
            if c<32: IDX[key,c]=i; CNT[key]=c+1
PF3=np.zeros((2048,16),dtype=np.int32); PR2=np.zeros((2048,16),dtype=np.int32); PCNT=np.zeros(2048,dtype=np.int32)
for f3 in range(1,65):
    for r2 in range(1,65):
        delta=(f3*27 + r2*f3*6 + r2*41) & 0x7ff
        c=PCNT[delta]
        if c<16: PF3[delta,c]=f3; PR2[delta,c]=r2; PCNT[delta]=c+1
print('max cnt idx',CNT.max(),'max pcnt',PCNT.max(), flush=True)

vlist=np.zeros(N,dtype=np.int32)
MEMO=np.full(1<<24, -1, dtype=np.int64)
MASK=(1<<24)-1

@njit
def mhash(key):
    return ((key * np.int64(-7046029254386353131)) >> np.int64(40)) & MASK

@njit
def memo_has(key, MEMO):
    h=mhash(key)
    while True:
        v=MEMO[h]
        if v==key: return True
        if v==-1: return False
        h=(h+1)&MASK

@njit
def memo_add(key, MEMO):
    h=mhash(key)
    while True:
        v=MEMO[h]
        if v==key: return
        if v==-1:
            MEMO[h]=key; return
        h=(h+1)&MASK

@njit
def sub(pos, depth, f0, target, r13, size, TABLE, IDX, CNT, PF3, PR2, PCNT, vlist, MEMO):
    if size == 1:
        for v in range(4):
            f2 = v & 3
            val = (pos*0x49 + depth*0x5b + f0*0x165 + f2*0x1eb) & 0x7ff
            if TABLE[r13*2048 + val] == target:
                vlist[pos] = v
                return True
        return False
    key = np.int64(pos) | (np.int64(depth)<<7) | (np.int64(f0)<<11) | (np.int64(target)<<14) | (np.int64(r13)<<21) | (np.int64(size)<<28)
    if memo_has(key, MEMO):
        return False
    block = r13 + size - 1
    k2 = block*65 + target
    n = CNT[k2]
    if n == 0:
        memo_add(key, MEMO); return False
    for v in range(4,8):
        f2 = v & 3
        base = (pos*0x49 + depth*0x5b + f0*0x165 + f2*0x1eb) & 0x7ff
        f0L = (3*f0 + 5*f2 + pos + depth) & 7
        for ii in range(n):
            val = IDX[k2, ii]
            delta = (val - base) & 0x7ff
            for pi in range(PCNT[delta]):
                f3 = PF3[delta, pi]; r2 = PR2[delta, pi]
                for s1 in range(1, size-1, 2):
                    s2 = size - 1 - s1
                    if sub(pos+1, depth+1, f0L, f3, r13, s1, TABLE, IDX, CNT, PF3, PR2, PCNT, vlist, MEMO):
                        r13b = r13 + s1
                        f0R = (3*f2 + f0 + f3 + r13b) & 7
                        if sub(pos+1+s1, depth+1, f0R, r2, r13b, s2, TABLE, IDX, CNT, PF3, PR2, PCNT, vlist, MEMO):
                            vlist[pos] = v
                            return True
    memo_add(key, MEMO)
    return False

if __name__=='__main__':
    t0=time.time()
    ok=sub(0,0,5,19,0,79, TABLE, IDX, CNT, PF3, PR2, PCNT, vlist, MEMO)
    print('ok',ok,'time',time.time()-t0, flush=True)
    if ok:
        vl=[int(x) for x in vlist]
        print('vlist',vl)
        seats=list(range(N)); arr=[None]*N
        stack=[[5,0,0,0,0]]; sp=0; r14=0; r13=0; r12=0
        def push(sp, ent):
            if len(stack)<=sp: stack.append(ent)
            else: stack[sp]=ent
        while True:
            e=stack[sp]; typ=e[4]
            if typ==0:
                v=vl[r14]
                f0=e[0]; f2=v&3
                cur_idx=(11*f0 + 7*r14) % (N-r14)
                orig=seats.pop(cur_idx)
                arr[orig]=(v + f0 + r14) % 8
                e=[f0, r14, f2, 0, 0]
                if v<=3:
                    val=(r14*0x49 + sp*0x5b + f0*0x165 + f2*0x1eb) & 0x7ff
                    t=int(TABLE[r13*2048+val])
                    if sp==0: break
                    sp-=1; r13+=1; r12=t; r14+=1
                else:
                    e[4]=1
                    child_f0=(3*f0+5*f2+r14+sp)&7
                    stack[sp]=e; push(sp+1,[child_f0,0,0,0,0]); sp+=1; r14+=1
            elif typ==1:
                e2=[e[0],e[1],e[2],r12,2]
                child_f0=(3*e[2]+e[0]+r12+r13)&7
                stack[sp]=e2; push(sp+1,[child_f0,0,0,0,0]); sp+=1
            else:
                f0,f1,f2,f3,typ=e
                val=(f1*0x49 + sp*0x5b + f0*0x165 + f2*0x1eb + f3*0x1b + r12*f3*6 + r12*0x29) & 0x7ff
                t=int(TABLE[r13*2048+val])
                if sp==0: break
                sp-=1; r13+=1; r12=t
        print('arr',arr)
        flag='0xV01D{'+''.join(ALPHA[x] for x in arr)+'}'
        print('FLAG',flag)
        import emu_choir
        print('emulated choir:', emu_choir.run_main(flag.encode())[0])
