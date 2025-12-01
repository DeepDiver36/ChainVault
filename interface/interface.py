import os
import time
from typing import Dict, Optional
from blockchain.blockchain_fs import BlockchainFileSystem


class BlockchainFSInterface:
    def __init__(self, image_file: str = "blockchain_fs.img"):
        self.fs = BlockchainFileSystem(image_file)
        self.current_user = None
    
    def login(self, private_key:str = None):
        self.current_user = self.fs.login(private_key)
        if private_key:
            print(f"Logged in with existing account: {self.current_user.address}")
        else:
            print(f"Created new account: {self.current_user.address}")
            print(f"Save your private key: {self.current_user.get_private_key_hex()}")
        return self.current_user
    
    def logout(self):
        self.fs.logout()
        self.current_user = None
        print("Logout Successful")

    def get_current_directory(self) -> str:
        return self.fs.current_directory
    
    def change_directory(self, path: str) -> bool:

        if not self.current_user:
            print("Please login first")
            return False

        normalized_path = self.fs._normalize_path(path)
        
        if self.fs.directory_exists(normalized_path):
            transaction = self.fs.create_signed_transaction({
                "type": "change_directory",
                "path": normalized_path,
                "timestamp": time.time(),
                "critical": True
            })
            return self.fs.add_transaction(transaction)
        else:
            print(f"Directory not found: {normalized_path}")
            return False
    
    def create_file(self, path: str, content: str = "") -> bool:
        if not self.current_user:
            print("Please login first")
            return False

        normalized_path = self.fs._normalize_path(path)
        transaction = self.fs.create_signed_transaction({
            "type": "create_file",
            "path": normalized_path,
            "content": content,
            "timestamp": time.time(),
            "critical": True
        })
        return self.fs.add_transaction(transaction)
    
    def write_file(self, path: str, content: str) -> bool:
        if not self.current_user:
            print("Please login first")
            return False

        normalized_path = self.fs._normalize_path(path)
        transaction = self.fs.create_signed_transaction({
            "type": "write_file",
            "path": normalized_path,
            "content": content,
            "timestamp": time.time(),
            "critical": True
        })
        return self.fs.add_transaction(transaction)
    
    def read_file(self, path: str) -> Optional[str]:
        if not self.current_user:
            print("Please login first")
            return None
        
        normalized_path = self.fs._normalize_path(path)

        if not self.fs.permissions.can_read(normalized_path, self.current_user.address):
            print("Access denied")
            return None

        if self.fs.file_exists(normalized_path):
            return self.fs.file_system_state["files"][normalized_path]["content"]
        
        print(f"File {path} not found")
        return None
    
    def delete_file(self, path: str) -> bool:
        if not self.current_user:
            print("Please login first")
            return False
        
        normalized_path = self.fs._normalize_path(path)
        transaction = self.fs.create_signed_transaction({
            "type": "delete_file",
            "path": normalized_path,
            "timestamp": time.time(),
            "critical": True
        })
        return self.fs.add_transaction(transaction)
    
    def create_directory(self, path: str) -> bool:
        if not self.current_user:
            print("Please login first")
            return False
        
        normalized_path = self.fs._normalize_path(path)
        transaction = self.fs.create_signed_transaction({
            "type": "create_directory",
            "path": normalized_path,
            "timestamp": time.time(),
            "critical": True
        })
        success = self.fs.add_transaction(transaction)
        if success:
            self.fs.force_block_creation()  # Force immediate block for directory operations
        return success
    
    def delete_directory(self, path: str) -> bool:
        if not self.current_user:
            print("Please login first")
            return False

        normalized_path = self.fs._normalize_path(path)
        transaction = self.fs.create_signed_transaction({
            "type": "delete_directory",
            "path": normalized_path,
            "timestamp": time.time(),
            "critical": True
        })
        success = self.fs.add_transaction(transaction)
        if success:
            self.fs.force_block_creation()  # Force immediate block for directory operations
        return success
    
    def list_directory(self, path: str = None) -> Dict:
        if not self.current_user:
            return {"files": [], "directories": [], "error": "Not logged in"}

        if path is None:
            target_path = self.fs.current_directory
        else:
            target_path = self.fs._normalize_path(path)
        
        if not self.fs.directory_exists(target_path):
            return {"files": [], "directories": [], "error": "Directory not found"}
        
        result = {"files": [], "directories": []}
        
        for file_path, file_data in self.fs.file_system_state["files"].items():
            file_dir = os.path.dirname(file_path)
            if file_dir == target_path:
                owner = self.fs.get_file_owner(file_path)
                is_owner = owner == self.current_user.address
                result["files"].append({
                    "name": os.path.basename(file_path),
                    "size": file_data["size"],
                    "modified": file_data["modified"],
                    "owner": owner,
                    "is_owner": is_owner
                })
        
        for dir_path in self.fs.file_system_state["directories"]:
            if dir_path == target_path or dir_path == "/":
                continue
            parent_dir = os.path.dirname(dir_path)
            if parent_dir == target_path:
                result["directories"].append(os.path.basename(dir_path))
        
        return result
    
    def get_file_info(self, path: str) -> Optional[Dict]:
        normalized_path = self.fs._normalize_path(path)
        if self.fs.file_exists(normalized_path):
            file_data = self.fs.file_system_state["files"][normalized_path].copy()
            file_data["path"] = normalized_path
            return file_data
        return None
    
    def get_blockchain_info(self) -> Dict:
        return {
            "blocks": len(self.fs.chain),
            "pending_transactions": len(self.fs.current_transactions),
            "difficulty": self.fs.difficulty,
            "valid": self.fs.validate_chain(),
            "total_files": len(self.fs.file_system_state["files"]),
            "total_directories": len(self.fs.file_system_state["directories"])
        }
    
    def get_file_owner(self, path: str) -> Optional[str]:
        return self.fs.get_file_owner(path)

    def force_block_creation(self):
        """Force creation of a new block with pending transactions"""
        self.fs.force_block_creation()