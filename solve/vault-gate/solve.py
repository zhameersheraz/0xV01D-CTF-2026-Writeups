import struct, sys, time
from unicorn import *
from unicorn.x86_const import *
inp = 'AAAAAAAA\n'
src = open('emu.py').read(); head = src.split("eip = 0x80490bc")[0]
sys.argv = ['emu.py', inp, '--quiet']
exec(head)
INBUF = 0x861e1b0
MEM_LO, MEM_HI = 0x8074000, 0x8820000
eip = 0x80490bc; sig = 0
while sig < 2564:
    try:
        mu.emu_start(eip, 0, count=0); break
    except UcError as ex:
        e = mu.reg_read(UC_X86_REG_EIP)
        if ex.errno == UC_ERR_INSN_INVALID: sig += 1; eip = 0x8049137
        elif ex.errno in (UC_ERR_READ_UNMAPPED, UC_ERR_WRITE_UNMAPPED, UC_ERR_FETCH_UNMAPPED, UC_ERR_READ_PROT, UC_ERR_WRITE_PROT, UC_ERR_FETCH_PROT): eip = 0x80490b0
        else: raise
ctx = mu.context_save(); eip0 = mu.reg_read(UC_X86_REG_EIP)
mem = bytes(mu.mem_read(MEM_LO, MEM_HI-MEM_LO)); stk = bytes(mu.mem_read(STACK_BASE, STACK_SIZE))
def restore():
    mu.mem_write(MEM_LO, mem); mu.mem_write(STACK_BASE, stk); mu.context_restore(ctx)
def run_passes(n):
    e = 0x8049137; done = 0
    while done < n:
        try:
            mu.emu_start(e, 0, count=0); return
        except UcError as ex:
            if ex.errno == UC_ERR_INSN_INVALID: done += 1; e = 0x8049137
            elif ex.errno in (UC_ERR_READ_UNMAPPED, UC_ERR_WRITE_UNMAPPED, UC_ERR_FETCH_UNMAPPED, UC_ERR_READ_PROT, UC_ERR_WRITE_PROT, UC_ERR_FETCH_PROT): e = 0x80490b0
            else: raise
def get_flag():
    return struct.unpack('<I', mu.mem_read(0x861e184, 4))[0]
prefix = b''
for i in range(8):
    npass = 3 + 133*i
    cands = []
    t0 = time.time()
    for c in range(256):
        restore()
        buf = bytearray(40)
        buf[:len(prefix)] = prefix
        buf[len(prefix)] = c
        for j in range(len(prefix)+1, 8): buf[j] = 0x41
        buf[8] = 0x0a
        mu.mem_write(INBUF, bytes(buf))
        run_passes(npass)
        if get_flag() == 1:
            cands.append(c)
    print('pos', i, 'passes', npass, 'cands', [chr(c) if 32<=c<127 else hex(c) for c in cands], 'time', round(time.time()-t0,1))
    if len(cands) != 1:
        print('unexpected candidate count'); break
    prefix += bytes([cands[0]])
    print('prefix so far:', prefix)
print('PIN:', prefix)
