import sys

import pefile

PATH = sys.argv[1] if len(sys.argv) > 1 else "MidnightLoader.exe"
VA = 0x140004680
SIZE = 32

pe = pefile.PE(PATH)
data = open(PATH, "rb").read()
rva = VA - pe.OPTIONAL_HEADER.ImageBase
for s in pe.sections:
    if s.VirtualAddress <= rva < s.VirtualAddress + s.SizeOfRawData:
        off = s.PointerToRawData + rva - s.VirtualAddress
        print("STATIC_SESSION_FLAG @ 0x%x" % VA)
        print(data[off:off + SIZE].decode())
        break
