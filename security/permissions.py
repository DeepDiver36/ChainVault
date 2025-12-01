import os
import json
import hashlib
import time
import pickle
from datetime import datetime
from typing import List, Dict, Any, Optional
import ecdsa
import base58


class FilePermission:
    """Manages file permissions and ownership"""
    def __init__(self):
        self.file_owners: Dict[str, str] = {}
        self.file_permissions: Dict[str, Dict[str, bool]] = {}
    
    def set_owner(self, file_path: str, owner_address: str):
        self.file_owners[file_path] = owner_address
        if file_path not in self.file_permissions:
            self.file_permissions[file_path] = {}
        self.file_permissions[file_path][owner_address] = True
    
    def grant_access(self, file_path: str, user_address: str, can_write: bool = False):
        if file_path in self.file_permissions:
            self.file_permissions[file_path][user_address] = can_write
    
    def revoke_access(self, file_path: str, user_address: str):
        if file_path in self.file_permissions and user_address in self.file_permissions[file_path]:
            del self.file_permissions[file_path][user_address]
    
    def can_read(self, file_path: str, user_address: str) -> bool:
        if file_path not in self.file_permissions:
            return True
        return user_address in self.file_permissions[file_path]
    
    def can_write(self, file_path: str, user_address: str) -> bool:
        if file_path not in self.file_owners:
            return True
        if file_path not in self.file_permissions:
            return False
        return self.file_permissions[file_path].get(user_address, False)
    
    def is_owner(self, file_path: str, user_address: str) -> bool:
        return self.file_owners.get(file_path) == user_address