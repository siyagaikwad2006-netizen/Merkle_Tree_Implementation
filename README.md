# ⛓ Blockchain + Merkle Tree Explorer

> **Final Year / Placement Level Project** — Python | Tkinter | SHA-256 | Data Structures

---

## 📁 Folder Structure

```
blockchain_project/
├── main.py            # Entry point — launch GUI or run tests
├── merkle_tree.py     # MerkleNode + MerkleTree (binary tree DS)
├── block.py           # Block class (linked-list node)
├── blockchain.py      # Blockchain (linked list of blocks)
├── gui.py             # Full Tkinter GUI (5 tabs)
├── blockchain_data.json  # Auto-generated when you click Save
└── README.md          # This file
```

---

## 🚀 How to Run

### Requirements
- Python 3.8+
- No external libraries — only stdlib (`tkinter`, `hashlib`, `json`, `datetime`)

### Launch GUI
```bash
cd blockchain_project
python main.py
```

### Run Test Suite
```bash
python main.py --test
```

---

## 🎮 How to Use (Step-by-step)

| Step | Action |
|------|--------|
| 1 | Go to **Transactions** tab — type a transaction and press Enter or click **Add Transaction** |
| 2 | Add 2–6 transactions |
| 3 | Click **Build Merkle Tree** — see the tree drawn on the canvas (Merkle Tree tab) |
| 4 | Click **Create Block** — block is added to the chain |
| 5 | Go to **Block Info** tab to see the full block details |
| 6 | Go to **Blockchain** tab → **Validate Chain** — all green ✅ |
| 7 | Click **Tamper Block 1** → **Validate Chain** — see block turn red ❌ |
| 8 | Go to **Merkle Proof** tab → choose block/tx index → **Generate & Verify Proof** |
| 9 | **Save** to JSON; **Load** from JSON |

---

## 🧠 Data Structure Explanation

### 1. Merkle Tree (Binary Tree)

```
          [ROOT]
         /      \
     [H01]      [H23]
    /    \      /    \
 [H0]  [H1]  [H2]  [H3]
  TX0   TX1   TX2   TX3
```

- Each leaf = SHA-256(transaction)
- Each internal node = SHA-256(left_child_hash + right_child_hash)
- Root = single 64-char fingerprint of ALL transactions
- If any TX changes → its leaf hash changes → parent changes → root changes

**Classes used:** `MerkleNode`, `MerkleTree`

**Time Complexity:**
| Operation | Complexity |
|-----------|-----------|
| Build tree | O(n) |
| Generate proof | O(log n) |
| Verify proof | O(log n) |

### 2. Blockchain (Singly Linked List)

```
[Genesis] ←──prev_hash── [Block 1] ←──prev_hash── [Block 2] …
```

Each block stores the **hash of the previous block**. If Block 1 is tampered:
1. Block 1's hash changes
2. Block 2's `previous_hash` no longer matches Block 1's hash
3. **Cascade failure** — detected by `validate_chain()`

**Classes used:** `Block`, `Blockchain`

**Time Complexity:**
| Operation | Complexity |
|-----------|-----------|
| Add block | O(n_tx) |
| Validate chain | O(N) |
| Save/Load | O(N) |

---

## 📦 Sample Input / Output

### Input (transactions)
```
Alice → Bob: 10 BTC
Bob → Carol: 3 BTC
Carol → Dave: 1 BTC
Dave → Eve: 7 BTC
```

### Merkle Tree Build Log (sample)
```
🌿 Building Merkle Tree for 4 transaction(s).
  Leaf 0: sha256('Alice → Bob: 10 BTC') = a3f8c2d1e9b04712…
  Leaf 1: sha256('Bob → Carol: 3 BTC')  = 77e1f0293abc1234…
  Leaf 2: sha256('Carol → Dave: 1 BTC') = 4cb9a3120fed5678…
  Leaf 3: sha256('Dave → Eve: 7 BTC')   = 9d2e7f8b1c3a9abc…

📐 Level 1 — 4 node(s) → pairing
  sha256(a3f8c2d1…  +  77e1f029…)  =  e52ab9c1d0123456…
  sha256(4cb9a312…  +  9d2e7f8b…)  =  1a8f2bcd9876fedc…

📐 Level 2 — 2 node(s) → pairing
  sha256(e52ab9c1…  +  1a8f2bcd…)  =  <MERKLE ROOT>

✅ Merkle Root: 3d7e9f1a2b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c
```

### Block Output
```
Block #1
  Index        : 1
  Timestamp    : 2024-01-15T10:23:45.123456+00:00
  Transactions : 4
  Merkle Root  : 3d7e9f1a2b4c5d6e…
  Prev Hash    : <hash of genesis block>
  Block Hash   : <SHA-256 of this block's header>
```

---

## 🧪 Test Cases

| # | Test | Expected Result |
|---|------|-----------------|
| 1 | Build chain + validate | ✅ Valid, no bad blocks |
| 2 | Tamper block 1 | ❌ Block 1 detected as invalid |
| 3 | Add empty transaction list | ValueError raised |
| 4 | 3 transactions (odd) | Merkle Root generated (last node duplicated) |
| 5 | Merkle Proof for all 4 TXs | All proofs verify correctly |
| 6 | Save → Load → validate | Chain valid, hashes match |
| 7 | Load malformed JSON | ValueError raised |

Run all: `python main.py --test`

---

## 💡 Possible Improvements (Interview Talking Points)

| Feature | How |
|---------|-----|
| Proof-of-Work mining | Add difficulty target; increment nonce until hash starts with N zeros |
| Digital signatures | Use RSA/ECDSA to sign transactions per user |
| P2P network | Use `socket` or `asyncio` for multi-node consensus |
| UTXO model | Track unspent outputs; validate double-spend |
| Patricia Trie | Use for world-state storage (Ethereum-style) |
| Persistent DB | Replace JSON with SQLite or LevelDB |
| REST API | Expose `/add_tx`, `/mine`, `/chain` via Flask |
| Visualisation | Use networkx + matplotlib for richer tree graphs |

---

## 🔐 Security Properties

1. **Immutability** — SHA-256 is collision-resistant; altering a block changes its hash
2. **Chain binding** — each block cryptographically references its parent
3. **Merkle efficiency** — verify 1 TX in O(log n) without downloading all TXs
4. **Tamper evidence** — any mutation is detectable by `validate_chain()`

---

*Built with Python stdlib — no external dependencies required.*
