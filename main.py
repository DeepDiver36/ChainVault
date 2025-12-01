from datetime import datetime
from interface.interface import BlockchainFSInterface

def main():
    print("=== Blockchain File System ===")
    print("A persistent file system backed by blockchain technology")
    print("All operations are recorded in blocks and saved to disk image\n")
    
    image_file = input("Enter disk image filename (default: blockchain_fs.img): ").strip()
    if not image_file:
        image_file = "blockchain_fs.img"
    
    interface = BlockchainFSInterface(image_file)
    
    commands = {
        'help': 'Show this help message',
        'login [private_key]': 'Login or create account',
        'whoami': 'Show current user',
        'pwd': 'Print current working directory',
        'cd <path>': 'Change directory',
        'ls [path]': 'List directory contents',
        'mkdir <path>': 'Create directory',
        'rmdir <path>': 'Remove directory',
        'create <file> [content]': 'Create file',
        'write <file> <content>': 'Write to file',
        'read <file>': 'Read file content',
        'rm <file>': 'Delete file',
        'info <file>': 'Get file information',
        'owner <file>': 'Show file owner',
        'blockchain': 'Show blockchain info',
        'validate': 'Validate blockchain',
        'flush': 'Force block creation',
        'quit': 'Exit the file system'
    }
    
    print("\nAvailable commands:")
    for cmd, desc in commands.items():
        print(f"  {cmd:20} - {desc}")
    
    while True:
        try:
            current_user = interface.fs.get_current_user()
            user_prompt = f"[{current_user[:8]}...]" if current_user else "[not logged in]"
            
            current_dir = interface.get_current_directory()
            if current_dir == "/":
                prompt = f"blockchain-fs:{image_file} {user_prompt}/$ "
            else:
                prompt = f"blockchain-fs:{image_file} {user_prompt} {current_dir}$ "
            
            user_input = input(prompt).strip()
            if not user_input:
                continue
            
            parts = user_input.split()
            command = parts[0].lower()
            args = parts[1:]
            
            if command == 'quit':
                if interface.fs.current_transactions:
                    interface.force_block_creation()
                print("Goodbye!")
                break
            
            elif command == 'help':
                for cmd, desc in commands.items():
                    print(f"  {cmd:20} - {desc}")
            
            elif command == 'login':
                private_key = args[0] if args else None
                interface.login(private_key)

            elif command == 'logout':
                interface.logout()

            elif command == 'whoami':
                current_user = interface.fs.get_current_user()
                if current_user:
                    print(f"Logged in as: {current_user}")
                else:
                    print("Not logged in")

            elif command == 'pwd':
                print(interface.get_current_directory())
            
            elif command == 'cd':
                if not current_user:
                    print("Please login first: 'login'")

                if not args:
                    print("Usage: cd <path>")
                else:
                    success = interface.change_directory(args[0])
                    if success:
                        print(f"Changed to directory: {interface.get_current_directory()}")
            
            elif command == 'ls':
                path = args[0] if args else None
                contents = interface.list_directory(path)
                
                if "error" in contents:
                    print(f"Error: {contents['error']}")
                    continue
                
                current_path = path if path else interface.get_current_directory()
                print(f"Contents of {current_path}:")
                
                for dir_name in sorted(contents["directories"]):
                    print(f"  [DIR]  {dir_name}/")
                
                for file_info in sorted(contents["files"], key=lambda x: x["name"]):
                    modified = datetime.fromtimestamp(file_info["modified"]).strftime('%Y-%m-%d %H:%M')
                    owner_flag = " 👑" if file_info["is_owner"] else ""
                    print(f"  [FILE] {file_info['name']} ({file_info['size']} bytes, {modified}){owner_flag}")
                
                if not contents["directories"] and not contents["files"]:
                    print("  (empty directory)")
            
            elif command == 'mkdir':
                if not interface.current_user:
                    print("Please login first: 'login'")
                if not args:
                    print("Usage: mkdir <path>")
                else:
                    success = interface.create_directory(args[0])
                    if success:
                        print(f"Directory {args[0]} created")
            
            elif command == 'rmdir':
                if not interface.current_user:
                    print("Please login first: 'login'")
                if not args:
                    print("Usage: rmdir <path>")
                else:
                    success = interface.delete_directory(args[0])
                    if success:
                        print(f"Directory {args[0]} deleted")
            
            elif command == 'create':
                if not interface.current_user:
                    print("Please login first: 'login'")

                if len(args) < 1:
                    print("Usage: create <file> [content]")
                else:
                    content = " ".join(args[1:]) if len(args) > 1 else ""
                    success = interface.create_file(args[0], content)
                    if success:
                        print(f"File {args[0]} created (you are the owner)")
            
            elif command == 'write':
                if not interface.current_user:
                    print("Please login first: 'login'")

                if len(args) < 2:
                    print("Usage: write <file> <content>")
                else:
                    content = " ".join(args[1:])
                    success = interface.write_file(args[0], content)
                    if success:
                        print(f"Content written to {args[0]}")
            
            elif command == 'read':
                if not interface.current_user:
                    print("Please login first: 'login'")

                if not args:
                    print("Usage: read <file>")
                else:
                    content = interface.read_file(args[0])
                    if content is not None:
                        print(f"Content of {args[0]}:")
                        print("─" * 40)
                        print(content)
                        print("─" * 40)
                    # else:
                    #     print(f"File {args[0]} not found")
            
            elif command == 'rm':
                if not interface.current_user:
                    print("Please login first: 'login'")
                if not args:
                    print("Usage: rm <file>")
                else:
                    success = interface.delete_file(args[0])
                    if success:
                        print(f"File {args[0]} deleted")
                    else:
                        print(f"File {args[0]} not found")
            
            elif command == 'info':
                if not args:
                    print("Usage: info <file>")
                else:
                    info = interface.get_file_info(args[0])
                    if info:
                        print(f"File info for {args[0]}:")
                        print(f"  Path: {info['path']}")
                        print(f"  Size: {info['size']} bytes")
                        print(f"  Created: {datetime.fromtimestamp(info['created']).strftime('%Y-%m-%d %H:%M:%S')}")
                        print(f"  Modified: {datetime.fromtimestamp(info['modified']).strftime('%Y-%m-%d %H:%M:%S')}")
                    else:
                        print(f"File {args[0]} not found")
            
            elif command == 'blockchain':
                info = interface.get_blockchain_info()
                print("Blockchain Information:")
                print(f"  Blocks: {info['blocks']}")
                print(f"  Pending transactions: {info['pending_transactions']}")
                print(f"  Difficulty: {info['difficulty']}")
                print(f"  Valid: {'✓' if info['valid'] else '✗'}")
                print(f"  Total files: {info['total_files']}")
                print(f"  Total directories: {info['total_directories']}")
            
            elif command == 'validate':
                if interface.fs.validate_chain():
                    print("✓ Blockchain is valid")
                else:
                    print("✗ Blockchain is invalid!")
            
            elif command == 'flush':
                interface.force_block_creation()
                print("Pending transactions flushed to new block")
            
            elif command == 'owner':
                if not args:
                    print("Usage: owner <file>")
                else:
                    owner = interface.get_file_owner(args[0])
                    if owner:
                        print(f"Owner of {args[0]}: {owner}")
                    else:
                        print(f"File {args[0]} not found or is public")
            
            else:
                print(f"Unknown command: {command}")
                print("Type 'help' for available commands")
        
        except KeyboardInterrupt:
            print("\n\nInterrupted. Use 'quit' to exit properly.")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()