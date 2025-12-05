# ChainVault — Blockchain-Backed Persistent File System

ChainVault is a **CLI-based persistent file system** backed by a **blockchain ledger** instead of traditional on-disk structures like inodes and superblocks.

Every file-system operation (create, write, delete, mkdir, cd, etc.) is recorded as a **signed transaction**, grouped into **blocks**, mined with **proof-of-work**, and stored inside a single **image file** (e.g. `blockchain_fs.img`).  
On startup, ChainVault **replays all blocks** to reconstruct the filesystem state.

---
## Python Dependencies
- ecdsa
- base58

## Key Features

- Persistent virtual filesystem stored in a single image file
- Blockchain-backed:
  - Each block contains operations (transactions), previous hash, nonce, and PoW hash
  - Tamper-evident chain validation
- Cryptographic identities:
  - Users identified by ECDSA key pairs (SECP256k1)
  - Bitcoin-style addresses derived from public keys
  - All operations are **digitally signed**
- Basic filesystem utilities:
  - `mkdir`, `rmdir`, `ls`, `cd`, `pwd`
  - `create`, `write`, `read`, `rm`, `info`
- Ownership & permissions:
  - Files tied to owner address
  - Write operations only allowed for owners (or authorized)
- Blockchain tools:
  - `blockchain` (stats)
  - `validate` (chain validation)
  - Auto / forced block creation with PoW
- Security extras:
  - Detection of blockchain tampering or corrupted image file
  - Optional rollback to last valid block using an admin key

---

## Project Structure

```text
ChainVault/
├── main.py                      # CLI entry point
├── interface/
│   └── interface.py             # User-facing interface (commands → FS operations)
├── blockchain/
│   ├── block.py                 # Block structure (index, ts, txs, prev_hash, nonce, hash)
│   └── blockchain_fs.py         # Core blockchain filesystem logic
└── security/
    ├── identity.py              # UserIdentity: keys, address, signing, verification
    └── permissions.py           # FilePermission: owners, read/write access control
