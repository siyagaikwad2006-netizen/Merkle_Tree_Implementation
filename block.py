"""
block.py
========
Defines a single Block in the blockchain.

DATA STRUCTURE NOTE
-------------------
Each Block is essentially a NODE in a singly-linked list:
    Block_0 ←─── Block_1 ←─── Block_2 ←─── ...
             (via prev_hash)   (via prev_hash)

The link is *cryptographic*: a block stores the hash of the previous
block's header, so tampering with any block breaks every chain after it.

Attributes stored in each block
--------------------------------
  index        : position in the chain (0 = Genesis)
  timestamp    : ISO-8601 UTC creation time
  transactions : list[str] — raw transaction strings
  merkle_root  : root hash of MerkleTree built on transactions
  previous_hash: hash of the preceding block (chain link)
  nonce        : simple integer for basic Proof-of-Work (optional demo)
  hash         : SHA-256 of (index + timestamp + merkle_root +
                              previous_hash + nonce)
"""

import hashlib
import json
from datetime import datetime, timezone
from typing import List, Optional

from merkle_tree import MerkleTree


# ---------------------------------------------------------------------------
# Block
# ---------------------------------------------------------------------------

class Block:
    """
    A single block in the blockchain.

    The block's own hash is computed over all its header fields so that
    any mutation is immediately detectable.
    """

    GENESIS_PREV_HASH = "0" * 64   # conventional sentinel for block 0

    def __init__(
        self,
        index: int,
        transactions: List[str],
        previous_hash: str = GENESIS_PREV_HASH,
        nonce: int = 0,
        timestamp: Optional[str] = None,
    ):
        """
        Parameters
        ----------
        index        : block height (0-based)
        transactions : list of raw transaction strings
        previous_hash: hash of the parent block
        nonce        : mining nonce (kept simple for demonstration)
        timestamp    : if provided (e.g. when loading from JSON), use this
                       instead of generating a new one
        """
        self.index         = index
        self.transactions  = transactions
        self.previous_hash = previous_hash
        self.nonce         = nonce

        # Timestamp — use provided value or generate fresh UTC timestamp
        self.timestamp = timestamp or datetime.now(timezone.utc).isoformat()

        # Build Merkle Tree over the transactions
        self._tree = MerkleTree(transactions)
        self.merkle_root = self._tree.merkle_root

        # Compute this block's own hash
        self.hash = self._compute_hash()

    # ------------------------------------------------------------------
    # Hashing
    # ------------------------------------------------------------------

    def _compute_hash(self) -> str:
        """
        SHA-256 of a deterministic JSON string built from header fields.

        We exclude `self.hash` itself (obviously) and the MerkleTree
        object (not serialisable / not part of the header).
        """
        header = {
            "index"        : self.index,
            "timestamp"    : self.timestamp,
            "transactions" : self.transactions,   # included so tamper changes hash
            "merkle_root"  : self.merkle_root,
            "previous_hash": self.previous_hash,
            "nonce"        : self.nonce,
        }
        raw = json.dumps(header, sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def recompute_hash(self) -> str:
        """Re-derive and *update* self.hash from current field values."""
        self.hash = self._compute_hash()
        return self.hash

    # ------------------------------------------------------------------
    # Merkle utilities (delegated to the tree)
    # ------------------------------------------------------------------

    @property
    def tree(self) -> MerkleTree:
        return self._tree

    def get_merkle_build_log(self):
        return self._tree.build_log

    def get_tree_lines(self):
        return self._tree.get_tree_lines()

    def get_level_data(self):
        return self._tree.get_level_data()

    def generate_merkle_proof(self, tx_index: int):
        return self._tree.generate_proof(tx_index)

    def verify_merkle_proof(self, tx: str, proof, expected_root: str):
        return self._tree.verify_proof(tx, proof, expected_root)

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        """Convert to a plain dict suitable for JSON storage."""
        return {
            "index"        : self.index,
            "timestamp"    : self.timestamp,
            "transactions" : self.transactions,
            "merkle_root"  : self.merkle_root,
            "previous_hash": self.previous_hash,
            "nonce"        : self.nonce,
            "hash"         : self.hash,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Block":
        """
        Reconstruct a Block from a stored dict.
        The hash is *not* recomputed here — the caller should validate it
        separately (see Blockchain.validate_chain).
        """
        block = cls(
            index         = data["index"],
            transactions  = data["transactions"],
            previous_hash = data["previous_hash"],
            nonce         = data.get("nonce", 0),
            timestamp     = data["timestamp"],
        )
        # Override computed hash with the stored one (for tamper detection)
        block.hash = data["hash"]
        return block

    # ------------------------------------------------------------------
    # Display helpers
    # ------------------------------------------------------------------

    def summary(self) -> str:
        """Return a compact multi-line summary of the block."""
        lines = [
            f"┌─── Block #{self.index} ───────────────────────────────",
            f"│ Timestamp    : {self.timestamp}",
            f"│ Transactions : {len(self.transactions)}",
            f"│ Merkle Root  : {self.merkle_root[:32]}…",
            f"│ Prev  Hash   : {self.previous_hash[:32]}…",
            f"│ Block Hash   : {self.hash[:32]}…",
            f"└───────────────────────────────────────────────────────",
        ]
        for i, tx in enumerate(self.transactions):
            lines.insert(3 + i, f"│   [{i}] {tx}")
        return "\n".join(lines)

    def __repr__(self) -> str:
        return f"Block(index={self.index}, hash={self.hash[:12]}…)"
