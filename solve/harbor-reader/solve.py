import hashlib
import sys

SO = sys.argv[1] if len(sys.argv) > 1 else "libreader.so"
ENTITLEMENT = "reader-plus"
SUBSCRIBER = "HL-7731-CORAL"
BLOB_OFF, BLOB_LEN = 0x6B0, 37
SALT = b":harbor-entitlement-v4"

blob = open(SO, "rb").read()[BLOB_OFF:BLOB_OFF + BLOB_LEN]
key = hashlib.sha256(SUBSCRIBER.encode() + SALT).digest()
stream = hashlib.sha256(key + b"\x00").digest() + hashlib.sha256(key + b"\x01").digest()[:5]
flag = bytes(a ^ b for a, b in zip(blob, stream)).decode()

print(f"entitlement {ENTITLEMENT}")
print(f"subscriber  {SUBSCRIBER}")
print(f"key         {key.hex()}")
print(f"flag        {flag}")
