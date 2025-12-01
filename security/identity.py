import os
import json
import hashlib
import time
import pickle
from datetime import datetime
from typing import List, Dict, Any, Optional
import ecdsa
import base58


class UserIdentity:
    """Represents a user with cryptographic identity"""
    def __init__(self, private_key: str = None):
        if private_key:
            try:
                # Attempt loading supplied private key
                key_bytes = bytes.fromhex(private_key.strip())

                # Valid SECP256k1 private keys are exactly 32 bytes
                if len(key_bytes) != 32:
                    raise ValueError("Invalid private key length. Must be 64 hex characters.")

                self.private_key = ecdsa.SigningKey.from_string(key_bytes, curve=ecdsa.SECP256k1)

            except Exception as e:
                print(f"❌ Invalid private key format: {e}")
                print("⚠ A new private key will be generated instead.\n")
                self.private_key = ecdsa.SigningKey.generate(curve=ecdsa.SECP256k1)
        else:
            self.private_key = ecdsa.SigningKey.generate(curve=ecdsa.SECP256k1)
        
        self.public_key = self.private_key.get_verifying_key()
        self.address = self.generate_address()
    
    def generate_address(self) -> str:
        """Generate Bitcoin-style address from public key"""
        public_key_bytes = self.public_key.to_string()
        sha256_hash = hashlib.sha256(public_key_bytes).digest()
        ripemd160_hash = hashlib.new('ripemd160', sha256_hash).digest()
        versioned_payload = b'\x1F' + ripemd160_hash
        checksum = hashlib.sha256(hashlib.sha256(versioned_payload).digest()).digest()[:4]
        full_payload = versioned_payload + checksum
        return base58.b58encode(full_payload).decode('ascii')
    
    def sign_transaction(self, transaction: Dict) -> str:
        """Sign a transaction with private key"""
        transaction_string = json.dumps(transaction, sort_keys=True)
        signature = self.private_key.sign(transaction_string.encode())
        return signature.hex()
    
    def verify_signature(self, transaction: Dict, signature: str, public_key: str) -> bool:
        """Verify a transaction signature"""
        try:
            transaction_string = json.dumps(transaction, sort_keys=True)
            vk = ecdsa.VerifyingKey.from_string(bytes.fromhex(public_key), curve=ecdsa.SECP256k1)
            return vk.verify(bytes.fromhex(signature), transaction_string.encode())
        except:
            return False
    
    def get_private_key_hex(self) -> str:
        return self.private_key.to_string().hex()
    
    def get_public_key_hex(self) -> str:
        return self.public_key.to_string().hex()