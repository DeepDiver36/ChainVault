import os
import json
import hashlib
import time
import pickle
from datetime import datetime
from typing import List, Dict, Any, Optional
import ecdsa
import base58
from security.permissions import FilePermission
from security.identity import UserIdentity
from blockchain.block import Block


class BlockchainFileSystem:

    def rebuild_state_from_chain(self):
        # reset state
        self.file_system_state = {"files": {}, "directories": set(["/"])}
        self.permissions = FilePermission()  # reset permission system

        for block in self.chain:
            for tx in block.transactions:
                self.apply_transaction(tx)



    def __init__(self, image_file: str = "blockchain_fs.img", difficulty: int = 2):
        self.image_file = image_file
        self.difficulty = difficulty
        self.chain: List[Block] = []
        self.current_transactions: List[Dict] = []
        self.file_system_state: Dict[str, Any] = {
            "files": {}, 
            "directories": set(["/"])
        }
        self.current_directory = "/"

        self.current_user: Optional[UserIdentity] = None
        self.permissions = FilePermission()
        
        self.load_from_image()
        # If the file exists but loading failed, stop the system
        if self.chain is None:
            print("\n🚨 Filesystem LOCKED — Blockchain integrity compromised.\n")
            exit()
        
        valid_index = self.validate_chain()
        if valid_index < len(self.chain) - 1:
            print("\n🚨 BLOCKCHAIN TAMPERING DETECTED — SYSTEM HALTED.\n")
            # print("Initiating rollback")
            
            while(True):
                ans = input("Do you want to rollback? (yes/no): ")
                if ans == "yes":
                    key = input(f"Enter the admin key to rollback to block #{valid_index}: ")
                    adminUser = UserIdentity(key)
                    if adminUser.address == "Ddu87hPjKtqP9x8aCPBhn9xiEfU6crVJmv":
                        self.rollback_to_valid_chain(valid_index)
                        break
                    else:
                        print("Invalid admin key")
                else:
                    exit()

       
            

        # Validate blockchain integrity
        self.rebuild_state_from_chain()

        if len(self.chain) == 0:
            self.create_genesis_block()
    

    def rollback_to_valid_chain(self, valid_index):
        print(f"⏪ Rolling back to block #{valid_index}...")

        # Trim chain to valid portion
        self.chain = self.chain[:valid_index + 1]

        # Reset filesystem state
        self.file_system_state = {"files": {}, "directories": set(["/"])}
        self.permissions = FilePermission()

        # Reapply only valid transactions
        for block in self.chain:
            for tx in block.transactions:
                self.apply_transaction(tx)

        self.save_to_image()
        print("✔ Rollback complete — system restored to last trusted state.\n")


    def create_genesis_block(self):
        genesis_transactions = [{
            "type": "genesis",
            "timestamp": time.time(),
            "data": "Genesis block for blockchain file system"
        }]
        genesis_block = Block(0, time.time(), genesis_transactions, "0")
        genesis_block.mine_block(self.difficulty)
        self.chain.append(genesis_block)
        self.save_to_image()
    
    def login(self, private_key: str = None) -> UserIdentity:
        self.current_user = UserIdentity(private_key)
        print(f"Logged in as: {self.current_user.address}")
        return self.current_user
    
    def logout(self):
        self.current_user = None
    
    def get_current_user(self) -> Optional[str]:
        return self.current_user.address if self.current_user else None


    def add_transaction(self, transaction: Dict):
        # Validate transaction before adding
        if not self.validate_transaction(transaction):
            return False
        
        self.current_transactions.append(transaction)
        
        if (len(self.current_transactions) >= 3 or 
            transaction.get("critical", False) or 
            transaction["type"] in ["create_directory", "change_directory", "delete_directory"]):
            self.create_new_block()
        
        return True
    
    def create_signed_transaction(self, transaction_data: Dict) -> Dict:
        """Create a transaction signed by current user"""
        if not self.current_user:
            raise Exception("No user logged in")
        
        transaction = {
            **transaction_data,
            "user_address": self.current_user.address,
            "public_key": self.current_user.get_public_key_hex(),
            "timestamp": time.time()
        }
        
        signature = self.current_user.sign_transaction(transaction)
        transaction["signature"] = signature
        
        return transaction


    def validate_transaction(self, transaction: Dict) -> bool:
        """Validate if a transaction can be executed"""
        op_type = transaction["type"]
        path = self._normalize_path(transaction["path"])
        user_address = transaction.get("user_address")
        
        if not user_address and op_type != "genesis":
            return False


        if op_type == "create_file":
            # Check if file already exists
            if path in self.file_system_state["files"]:
                print(f"Error: File {path} already exists")
                return False
            # Check if parent directory exists
            parent_dir = os.path.dirname(path)
            if parent_dir and not self.directory_exists(parent_dir):
                print(f"Error: Parent directory {parent_dir} does not exist")
                return False
        
        elif op_type == "write_file":
            # Check if file exists
            if path not in self.file_system_state["files"]:
                print(f"Error: File {path} does not exist")
                return False
            if not self.permissions.can_write(path, user_address):
                return False
        
        elif op_type == "delete_file":
            # Check if file exists
            if path not in self.file_system_state["files"]:
                print(f"Error: File {path} does not exist")
                return False
            if not self.permissions.can_write(path, user_address):
                return False
        
        elif op_type == "create_directory":
            # Check if directory already exists
            if self.directory_exists(path):
                print(f"Error: Directory {path} already exists")
                return False
        
        elif op_type == "delete_directory":
            # Check if directory exists and is not root
            if not self.directory_exists(path):
                print(f"Error: Directory {path} does not exist")
                return False
            if path == "/":
                print("Error: Cannot delete root directory")
                return False
            for file_path in self.file_system_state["files"]:
                if file_path.startswith(path + "/") and not self.permissions.can_write(file_path, user_address):
                    return False
        
        elif op_type == "change_directory":
            # Check if directory exists
            if not self.directory_exists(path):
                print(f"Error: Directory {path} does not exist")
                return False
        
        return True
    
    def create_new_block(self):
        if not self.current_transactions:
            return
        
        previous_block = self.chain[-1]
        new_block = Block(
            index=len(self.chain),
            timestamp=time.time(),
            transactions=self.current_transactions.copy(),
            previous_hash=previous_block.hash
        )
        new_block.mine_block(self.difficulty)
        self.chain.append(new_block)
        
        self.apply_transactions(self.current_transactions)
        self.current_transactions = []
        
        self.save_to_image()
        print(f"New block #{new_block.index} mined with {len(new_block.transactions)} transactions")
    
    def force_block_creation(self):
        """Force creation of a new block with pending transactions"""
        self.create_new_block()
    
    def apply_transactions(self, transactions: List[Dict]):
        for transaction in transactions:
            self.apply_transaction(transaction)
    
    def apply_transaction(self, transaction: Dict):
        op_type = transaction["type"]

        if op_type == "genesis":
            return
        # path = self._normalize_path(transaction["path"])
        path = self._normalize_path(transaction.get("path", "/"))


        user_address = transaction.get("user_address")
        
        if op_type == "create_file":
            content = transaction.get("content", "")
            self.file_system_state["files"][path] = {
                "content": content,
                "size": len(content),
                "created": transaction["timestamp"],
                "modified": transaction["timestamp"],
                "owner": user_address
            }
            self._ensure_directory_exists(os.path.dirname(path))
            self.permissions.set_owner(path, user_address)
        
        elif op_type == "write_file":
            if path in self.file_system_state["files"]:
                self.file_system_state["files"][path]["content"] = transaction["content"]
                self.file_system_state["files"][path]["size"] = len(transaction["content"])
                self.file_system_state["files"][path]["modified"] = transaction["timestamp"]
        
        elif op_type == "delete_file":
            if path in self.file_system_state["files"]:
                del self.file_system_state["files"][path]
                if path in self.permissions.file_owners:
                    del self.permissions.file_owners[path]
                if path in self.permissions.file_permissions:
                    del self.permissions.file_permissions[path]
        
        elif op_type == "create_directory":
            self._create_directory(path)
        
        elif op_type == "delete_directory":
            self._delete_directory(path)
        
        elif op_type == "change_directory":
            if self.directory_exists(path):
                self.current_directory = path
    
    def _normalize_path(self, path: str) -> str:
        if path.startswith('/'):
            normalized = os.path.normpath(path).replace('\\', '/')
        else:
            full_path = os.path.join(self.current_directory, path)
            normalized = os.path.normpath(full_path).replace('\\', '/')
        
        if normalized == '.':
            return '/'
        return normalized
    
    def _ensure_directory_exists(self, dir_path: str):
        if dir_path and not self.directory_exists(dir_path):
            self._create_directory(dir_path)
    
    def _create_directory(self, path: str):
        if path == '/':
            return
        
        parts = path.strip('/').split('/')
        current_path = ""
        for part in parts:
            current_path = current_path + '/' + part if current_path else '/' + part
            if not self.directory_exists(current_path):
                self.file_system_state["directories"].add(current_path)
    
    def _delete_directory(self, path: str):
        if path == '/':
            return
        
        if self.directory_exists(path):
            # Remove all files in this directory and subdirectories
            files_to_remove = [f for f in self.file_system_state["files"] 
                             if f == path or f.startswith(path + "/")]
            for file_path in files_to_remove:
                del self.file_system_state["files"][file_path]
            
            # Remove all subdirectories
            dirs_to_remove = [d for d in self.file_system_state["directories"] 
                            if d == path or d.startswith(path + "/")]
            for dir_path in dirs_to_remove:
                self.file_system_state["directories"].discard(dir_path)
            
            # If we're in the deleted directory, move to parent
            if self.current_directory == path or self.current_directory.startswith(path + "/"):
                self.current_directory = os.path.dirname(path) or '/'
    
    def directory_exists(self, path: str) -> bool:
        return path in self.file_system_state["directories"]
    
    def file_exists(self, path: str) -> bool:
        return path in self.file_system_state["files"]
    
    def list_my_files(self) -> List[str]:
        """List files accessible by current user"""
        if not self.current_user:
            return []
        
        user_address = self.current_user.address
        my_files = []
        
        for file_path in self.file_system_state["files"]:
            if self.permissions.can_read(file_path, user_address):
                my_files.append(file_path)
        
        return my_files
    
    def get_file_owner(self, path: str) -> Optional[str]:
        """Get owner of a file"""
        normalized_path = self._normalize_path(path)
        return self.permissions.file_owners.get(normalized_path)
    
    def save_to_image(self):
        data = {
            "chain": [block.to_dict() for block in self.chain],
            "current_transactions": self.current_transactions,
            "file_system_state": {
                "files": self.file_system_state["files"],
                "directories": list(self.file_system_state["directories"])
            },
            "current_directory": self.current_directory,
            "difficulty": self.difficulty
        }
        
        with open(self.image_file, 'wb') as f:
            pickle.dump(data, f)
    
    def load_from_image(self):
        if os.path.exists(self.image_file):
            try:
                with open(self.image_file, 'rb') as f:
                    data = pickle.load(f)

                self.chain = []
                for block_data in data["chain"]:
                    block = Block(
                        block_data["index"],
                        block_data["timestamp"],
                        block_data["transactions"],
                        block_data["previous_hash"],
                        block_data["nonce"]
                    )
                    block.hash = block_data["hash"]
                    self.chain.append(block)

                self.current_transactions = data.get("current_transactions", [])

                fs_state = data.get("file_system_state", {"files": {}, "directories": ["/"]})
                self.file_system_state = {
                    "files": fs_state.get("files", {}),
                    "directories": set(fs_state.get("directories", ["/"]))
                }

                self.current_directory = data.get("current_directory", "/")
                self.difficulty = data.get("difficulty", 2)

                print(f"Loaded blockchain from {self.image_file}")
                print(f"Chain length: {len(self.chain)} blocks")

            except Exception as e:
                print("\n⚠️  SECURITY ALERT: Blockchain file could not be parsed!")
                print("Possible causes: tampering, corruption, or unauthorized modification.")
                print(f"Error: {e}")
                self.chain = None   # << DO NOT RESET TO GENESIS
                return
        else:
            print("No existing image file found.")
            self.chain = []

    
    def validate_chain(self) -> int:
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i-1]
            
            if current_block.previous_hash != previous_block.hash:
                print(f"Invalid hash linkage at block {i}")
                return i - 1
            
            if current_block.hash != current_block.calculate_hash():
                print(f"Invalid block hash at block {i}")
                return i - 1
            
            if current_block.hash[:self.difficulty] != "0" * self.difficulty:
                print(f"Invalid proof of work at block {i}")
                return i - 1
        
        return len(self.chain) - 1