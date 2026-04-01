"""
merkle_tree.py
==============
Implements the Merkle Tree data structure used in blockchain to
efficiently verify transaction integrity.

DATA STRUCTURE: Binary Tree
- Each leaf node holds a SHA-256 hash of one transaction.
- Each internal node holds the SHA-256 hash of its two children's hashes.
- The root node holds the Merkle Root — a single fingerprint of ALL transactions.

TIME COMPLEXITY:
  - Build tree  : O(n)      — we process every leaf and every level once
  - Merkle proof: O(log n)  — we only traverse one path from leaf → root
  - Verify proof: O(log n)  — same single-path traversal
"""

import hashlib
from typing import Optional, List, Tuple, Dict


# ---------------------------------------------------------------------------
# Node class — basic building block of the tree
# ---------------------------------------------------------------------------

class MerkleNode:
    """
    A single node in the Merkle Tree.

    Attributes
    ----------
    hash_value : str
        64-char hex string (SHA-256 digest).
    left  : MerkleNode | None
        Left child (or None for leaf nodes).
    right : MerkleNode | None
        Right child (or None for leaf nodes).
    data  : str | None
        Original transaction text (only set on leaf nodes).
    """

    def __init__(
        self,
        hash_value: str,
        left: Optional["MerkleNode"] = None,
        right: Optional["MerkleNode"] = None,
        data: Optional[str] = None,
    ):
        self.hash_value = hash_value
        self.left = left
        self.right = right
        self.data = data          # raw transaction string (leaf only)
        self.is_leaf: bool = (left is None and right is None)

    def __repr__(self) -> str:
        tag = f"'{self.data}'" if self.is_leaf else "internal"
        return f"MerkleNode({tag}, hash={self.hash_value[:8]}…)"


# ---------------------------------------------------------------------------
# Helper — SHA-256 digest
# ---------------------------------------------------------------------------

def sha256(data: str) -> str:
    """Return lowercase hex SHA-256 digest of *data* (UTF-8 encoded)."""
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# MerkleTree class
# ---------------------------------------------------------------------------

class MerkleTree:
    """
    Binary Merkle Tree built over a list of transaction strings.

    The tree is stored implicitly through the root node; every node
    carries pointers to its children so the whole structure is
    navigable top-down (like a standard binary tree).

    Odd-number handling
    -------------------
    When a level has an odd count of nodes the last node is *duplicated*
    (standard Bitcoin-compatible behaviour) so every parent has exactly
    two children.

    Attributes
    ----------
    transactions : list[str]
        The original transaction strings (preserved for proof generation).
    root         : MerkleNode | None
        Root of the tree; None if no transactions were given.
    levels       : list[list[MerkleNode]]
        All levels of the tree, bottom (leaves) first.
        Useful for visualisation and step-by-step explanation.
    build_log    : list[str]
        Human-readable log of every hashing step performed during build.
    """

    def __init__(self, transactions: List[str]):
        self.transactions: List[str] = transactions
        self.root: Optional[MerkleNode] = None
        self.levels: List[List[MerkleNode]] = []   # index 0 = leaf level
        self.build_log: List[str] = []
        self._build()

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    @property
    def merkle_root(self) -> str:
        """Return hex Merkle Root, or empty string if tree is empty."""
        return self.root.hash_value if self.root else ""

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------

    def _build(self) -> None:
        """
        Construct the tree bottom-up.

        Step 1: Hash each transaction → leaf nodes   O(n)
        Step 2: Repeatedly pair nodes, hash them → parent nodes
                until one root remains               O(n) total
        """
        if not self.transactions:
            self.build_log.append("⚠ No transactions provided — empty tree.")
            return

        self.build_log.append(
            f"🌿 Building Merkle Tree for {len(self.transactions)} transaction(s)."
        )

        # ---- Level 0: leaf nodes ----------------------------------------
        leaf_nodes: List[MerkleNode] = []
        for i, tx in enumerate(self.transactions):
            h = sha256(tx)
            node = MerkleNode(hash_value=h, data=tx)
            leaf_nodes.append(node)
            self.build_log.append(
                f"  Leaf {i}: sha256('{tx}') = {h[:16]}…"
            )

        self.levels.append(leaf_nodes)
        current_level = leaf_nodes

        # ---- Levels 1..k: internal nodes ---------------------------------
        level_idx = 1
        while len(current_level) > 1:
            self.build_log.append(
                f"\n📐 Level {level_idx} — {len(current_level)} node(s) → "
                f"{'pairing' if len(current_level) > 1 else 'root'}"
            )

            # Duplicate last node if count is odd (Bitcoin rule)
            if len(current_level) % 2 == 1:
                dup = current_level[-1]
                current_level = current_level + [dup]
                self.build_log.append(
                    f"  ⚡ Odd count — duplicating last node {dup.hash_value[:16]}…"
                )

            next_level: List[MerkleNode] = []
            for i in range(0, len(current_level), 2):
                left  = current_level[i]
                right = current_level[i + 1]
                combined = left.hash_value + right.hash_value
                parent_hash = sha256(combined)
                parent = MerkleNode(
                    hash_value=parent_hash,
                    left=left,
                    right=right,
                )
                next_level.append(parent)
                self.build_log.append(
                    f"  sha256({left.hash_value[:8]}…  +  {right.hash_value[:8]}…)"
                    f"  =  {parent_hash[:16]}…"
                )

            self.levels.append(next_level)
            current_level = next_level
            level_idx += 1

        self.root = current_level[0]
        self.build_log.append(
            f"\n✅ Merkle Root: {self.root.hash_value}"
        )

    # ------------------------------------------------------------------
    # Merkle Proof
    # ------------------------------------------------------------------

    def generate_proof(self, tx_index: int) -> List[Dict]:
        """
        Generate an authentication path (Merkle Proof) for the transaction
        at *tx_index*.

        Returns a list of dicts, each with:
            {"hash": <str>, "direction": "left" | "right"}

        The verifier combines the target leaf's hash with each sibling
        in the list (respecting direction) to re-derive the root.

        Time complexity: O(log n)
        """
        if not self.levels or tx_index < 0 or tx_index >= len(self.transactions):
            return []

        proof: List[Dict] = []
        current_idx = tx_index

        for level in self.levels[:-1]:          # skip root level
            # Duplicate last if odd (mirrors build logic)
            padded = level[:]
            if len(padded) % 2 == 1:
                padded.append(padded[-1])

            # Determine sibling index
            if current_idx % 2 == 0:           # current is left child
                sibling_idx = current_idx + 1
                direction = "right"
            else:                               # current is right child
                sibling_idx = current_idx - 1
                direction = "left"

            sibling = padded[sibling_idx]
            proof.append({"hash": sibling.hash_value, "direction": direction})

            # Move up one level
            current_idx //= 2

        return proof

    def verify_proof(
        self, tx: str, proof: List[Dict], expected_root: str
    ) -> Tuple[bool, List[str]]:
        """
        Verify that *tx* is part of the tree whose Merkle Root is
        *expected_root* using the provided *proof* list.

        Returns (is_valid: bool, step_log: list[str])

        Time complexity: O(log n)
        """
        step_log: List[str] = []
        current_hash = sha256(tx)
        step_log.append(f"Start:  sha256('{tx}') = {current_hash[:16]}…")

        for step in proof:
            sibling_hash = step["hash"]
            direction    = step["direction"]
            if direction == "right":
                combined = current_hash + sibling_hash
                step_log.append(
                    f"+ right sibling {sibling_hash[:12]}…  "
                    f"→ sha256({current_hash[:8]}…{sibling_hash[:8]}…)"
                )
            else:
                combined = sibling_hash + current_hash
                step_log.append(
                    f"+ left sibling  {sibling_hash[:12]}…  "
                    f"→ sha256({sibling_hash[:8]}…{current_hash[:8]}…)"
                )
            current_hash = sha256(combined)
            step_log.append(f"  = {current_hash[:16]}…")

        is_valid = (current_hash == expected_root)
        step_log.append(
            f"\n{'✅ VALID' if is_valid else '❌ INVALID'} — "
            f"computed root: {current_hash[:16]}…\n"
            f"expected root: {expected_root[:16]}…"
        )
        return is_valid, step_log

    # ------------------------------------------------------------------
    # Text visualisation helpers
    # ------------------------------------------------------------------

    def get_tree_lines(self) -> List[str]:
        """
        Return a list of strings that draw the tree from root downward.
        Works well for up to ~8 transactions; beyond that the lines wrap.
        """
        if not self.root:
            return ["(empty tree)"]

        lines: List[str] = []
        self._collect_lines(self.root, "", True, lines)
        return lines

    def _collect_lines(
        self,
        node: Optional[MerkleNode],
        prefix: str,
        is_last: bool,
        lines: List[str],
    ) -> None:
        if node is None:
            return
        connector = "└── " if is_last else "├── "
        label = (
            f"[LEAF: {node.data[:20]}] {node.hash_value[:12]}…"
            if node.is_leaf
            else f"[NODE] {node.hash_value[:12]}…"
        )
        lines.append(prefix + connector + label)
        child_prefix = prefix + ("    " if is_last else "│   ")
        children = [c for c in [node.left, node.right] if c is not None]
        for i, child in enumerate(children):
            self._collect_lines(child, child_prefix, i == len(children) - 1, lines)

    def get_level_data(self) -> List[List[Dict]]:
        """
        Return all levels as plain dicts (for GUI canvas drawing).
        Each dict: {"hash": str, "is_leaf": bool, "data": str|None}
        """
        result = []
        for level in reversed(self.levels):      # root first
            row = []
            seen = set()
            for node in level:
                key = id(node)
                if key not in seen:
                    seen.add(key)
                    row.append({
                        "hash":    node.hash_value,
                        "is_leaf": node.is_leaf,
                        "data":    node.data,
                    })
            result.append(row)
        return result
