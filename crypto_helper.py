from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import os
import base64

# A hardcoded 256-bit (32 byte) key for both server and agent
KEY = b'0123456789abcdef0123456789abcdef' 

def encrypt(plaintext: str) -> str:
    aesgcm = AESGCM(KEY)
    nonce = os.urandom(12) # 96-bit nonce
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode(), None)
    # Combine nonce + ciphertext and base64 encode it
    return base64.b64encode(nonce + ciphertext).decode('utf-8')

def decrypt(encoded_data: str) -> str:
    aesgcm = AESGCM(KEY)
    data = base64.b64decode(encoded_data)
    nonce = data[:12]
    ciphertext = data[12:]
    return aesgcm.decrypt(nonce, ciphertext, None).decode('utf-8')
