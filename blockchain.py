"""
blockchain.py
=============
Implements the Blockchain as a singly-linked list of Block objects.

DATA STRUCTURE: Singly Linked List (cryptographically chained)
--------------------------------------------------------------
  Genesis Block (index=0)
      ↓  (previous_hash = "000…")
  Block 1
      ↓  (previous_hash = hash of Block 0)
  Block 2
      ↓  (previous_hash = hash of Block 1)
   ...

Each "link" is the cryptographic hash of the entire previous block header.
If Block k is tampered with:
  1. Block k's hash changes.
  2. Block k+1's previous_hash no longer matches Block k's hash.
  3. All subsequent blocks also become invalid.

This cascading invalidation is detected by validate_chain().

TIME COMPLEXITY
---------------
  add_block      : O(n_tx) — dominated by Merkle Tree build
  validate_chain : O(N × n_tx) — N blocks, each re-hashed
  save / load    : O(N)
"""

import json
import os
from typing import List, Tuple, Optional

from block import Block


# ---------------------------------------------------------------------------
# Blockchain
# ---------------------------------------------------------------------------

class Blockchain:
    """
    The full blockchain: a list (used as a linked structure) of Block objects.

    We store blocks in a Python list for O(1) index access but the
    semantic structure is a linked list — each block only *knows about*
    its predecessor through previous_hash.

    Attributes
    ----------
    chain : list[Block]
        Ordered list, index 0 = genesis block.
    """

    DEFAULT_SAVE_PATH = "blockchain_data.json"

    def __init__(self):
        self.chain: List[Block] = []
        self._create_genesis_block()

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------

    def _create_genesis_block(self) -> None:
        """
        The genesis block is the first block (index 0).
        It has no real transactions and its previous_hash is all zeros.
        """
        genesis = Block(
            index         = 0,
            transactions  = ["Genesis Block — Chain Initialized"],
            previous_hash = Block.GENESIS_PREV_HASH,
        )
        self.chain.append(genesis)

    # ------------------------------------------------------------------
    # Add block
    # ------------------------------------------------------------------

    def add_block(self, transactions: List[str]) -> Block:
        """
        Create a new block and append it to the chain.

        The new block's previous_hash is automatically set to the current
        last block's hash — this is the crucial 'link' in the linked list.

        Parameters
        ----------
        transactions : non-empty list of unique transaction strings

        Returns
        -------
        The newly created Block.

        Raises
        ------
        ValueError if transactions list is empty.
        """
        if not transactions:
            raise ValueError("Cannot add a block with no transactions.")

        last_block  = self.chain[-1]
        new_block   = Block(
            index         = len(self.chain),
            transactions  = transactions,
            previous_hash = last_block.hash,   # ← the linked-list link
        )
        self.chain.append(new_block)
        return new_block

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate_chain(self) -> Tuple[bool, List[int]]:
        """
        Walk every block and verify:
          1. The block's stored hash matches its recomputed hash.
          2. The block's previous_hash matches the *actual* hash of the
             preceding block.

        Returns
        -------
        (is_valid: bool, invalid_indices: list[int])
            is_valid        — True only if ALL blocks pass.
            invalid_indices — indices of every invalid block (empty if valid).

        Time complexity: O(N) blocks, each O(1) hash computation.
        """
        invalid_indices: List[int] = []

        for i, block in enumerate(self.chain):
            # 1. Recompute and compare
            expected_hash = block._compute_hash()
            if block.hash != expected_hash:
                invalid_indices.append(i)
                continue

            # 2. Chain link check (skip genesis)
            if i > 0:
                prev_block = self.chain[i - 1]
                if block.previous_hash != prev_block.hash:
                    invalid_indices.append(i)

        is_valid = len(invalid_indices) == 0
        return is_valid, invalid_indices

    # ------------------------------------------------------------------
    # Tampering (for demo / test purposes)
    # ------------------------------------------------------------------

    def tamper_block(self, index: int, new_transactions: List[str]) -> None:
        """
        Directly mutate a block's transactions WITHOUT updating its hash.
        This simulates an attacker attempting to alter the ledger.
        The block's hash will then mismatch its contents, making
        validate_chain() detect the tampering.

        Used in test cases and GUI 'Tamper' button.
        """
        if index < 0 or index >= len(self.chain):
            raise IndexError(f"Block index {index} out of range.")
        block = self.chain[index]
        block.transactions = new_transactions
        # Intentionally do NOT recompute block.hash → tamper is detectable

    # ------------------------------------------------------------------
    # Save & Load
    # ------------------------------------------------------------------

    def save(self, filepath: str = DEFAULT_SAVE_PATH) -> None:
        """
        Serialise the entire chain to a JSON file.

        Structure:
          { "blocks": [ {block_dict}, ... ] }
        """
        data = {"blocks": [b.to_dict() for b in self.chain]}
        with open(filepath, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)

    @classmethod
    def load(cls, filepath: str = DEFAULT_SAVE_PATH) -> "Blockchain":
        """
        Deserialise a blockchain from a JSON file.

        Returns a Blockchain instance whose chain is populated from the file.
        Raises FileNotFoundError or json.JSONDecodeError on bad input.
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"No file found at '{filepath}'.")

        with open(filepath, "r", encoding="utf-8") as fh:
            data = json.load(fh)

        if "blocks" not in data:
            raise ValueError("Invalid JSON: missing 'blocks' key.")

        bc = cls.__new__(cls)          # bypass __init__ (don't create genesis)
        bc.chain = []
        for block_data in data["blocks"]:
            bc.chain.append(Block.from_dict(block_data))

        return bc

    # ------------------------------------------------------------------
    # Convenience
    # ------------------------------------------------------------------

    @property
    def latest_block(self) -> Block:
        return self.chain[-1]

    def __len__(self) -> int:
        return len(self.chain)

    def __repr__(self) -> str:
        return f"Blockchain(blocks={len(self.chain)}, tip={self.latest_block.hash[:12]}…)"
