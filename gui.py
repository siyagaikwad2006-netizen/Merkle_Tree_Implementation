"""
gui.py
======
Modern Tkinter GUI for the Blockchain + Merkle Tree explorer.

Sections
--------
  1. Transaction Input   — add / clear transactions
  2. Merkle Tree View    — visualise the tree and build log
  3. Block Info          — details of the most-recently built block
  4. Blockchain View     — scrollable list of all blocks (red = invalid)
  5. Merkle Proof Panel  — select a TX, generate & verify proof

Colour scheme: dark "cyber" theme (inspired by blockchain explorers)
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import threading
from typing import List, Optional

from blockchain import Blockchain
from block import Block


# ---------------------------------------------------------------------------
# Theme constants
# ---------------------------------------------------------------------------

BG_DARK    = "#0d1117"
BG_PANEL   = "#161b22"
BG_CARD    = "#21262d"
BG_INPUT   = "#1c2128"
FG_PRIMARY = "#e6edf3"
FG_DIM     = "#8b949e"
FG_GREEN   = "#3fb950"
FG_RED     = "#f85149"
FG_YELLOW  = "#d29922"
FG_BLUE    = "#58a6ff"
FG_PURPLE  = "#bc8cff"
ACCENT     = "#238636"
BORDER     = "#30363d"

FONT_MONO  = ("Consolas", 10)
FONT_MONO_SM = ("Consolas", 9)
FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_LABEL = ("Segoe UI", 10)
FONT_BOLD  = ("Segoe UI", 10, "bold")


# ---------------------------------------------------------------------------
# Reusable styled widgets
# ---------------------------------------------------------------------------

def styled_button(parent, text, command, color=ACCENT, fg=FG_PRIMARY, width=18):
    btn = tk.Button(
        parent, text=text, command=command,
        bg=color, fg=fg,
        activebackground=FG_GREEN, activeforeground=BG_DARK,
        relief="flat", bd=0, padx=8, pady=6,
        font=FONT_BOLD, cursor="hand2", width=width,
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=_lighten(color)))
    btn.bind("<Leave>", lambda e: btn.config(bg=color))
    return btn


def _lighten(hex_color: str) -> str:
    """Return a slightly lighter version of a hex colour."""
    h = hex_color.lstrip("#")
    r, g, b = (min(255, int(h[i:i+2], 16) + 30) for i in (0, 2, 4))
    return f"#{r:02x}{g:02x}{b:02x}"


def section_label(parent, text):
    frm = tk.Frame(parent, bg=BG_DARK)
    tk.Label(frm, text=text, bg=BG_DARK, fg=FG_BLUE,
             font=FONT_TITLE).pack(anchor="w", padx=4)
    tk.Frame(frm, bg=BORDER, height=1).pack(fill="x", pady=(2, 6))
    return frm


def card_frame(parent, **kw):
    return tk.Frame(parent, bg=BG_CARD, bd=0, relief="flat",
                    highlightbackground=BORDER, highlightthickness=1, **kw)


def mono_text(parent, height=8, width=80):
    st = scrolledtext.ScrolledText(
        parent, height=height, width=width,
        bg=BG_INPUT, fg=FG_PRIMARY, insertbackground=FG_PRIMARY,
        font=FONT_MONO, relief="flat", bd=4,
        selectbackground=FG_BLUE, selectforeground=BG_DARK,
    )
    st.config(state="disabled")
    return st


def append_text(widget, text, tag=None):
    widget.config(state="normal")
    widget.insert("end", text, tag or "")
    widget.see("end")
    widget.config(state="disabled")


def clear_text(widget):
    widget.config(state="normal")
    widget.delete("1.0", "end")
    widget.config(state="disabled")


# ---------------------------------------------------------------------------
# Main Application Window
# ---------------------------------------------------------------------------

class BlockchainApp(tk.Tk):
    """
    Root application window.  Hosts a Notebook with 5 tabs.
    """

    def __init__(self):
        super().__init__()
        self.title("⛓  Blockchain + Merkle Tree Explorer")
        self.configure(bg=BG_DARK)
        self.geometry("1240x820")
        self.minsize(1000, 700)
        self.resizable(True, True)

        # State
        self.blockchain        = Blockchain()
        self.pending_txs: List[str] = []          # transactions not yet in a block
        self.current_block: Optional[Block] = None

        self._build_ui()
        self._refresh_blockchain_view()

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        # ── Top banner ──────────────────────────────────────────────
        banner = tk.Frame(self, bg="#010409", height=48)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        tk.Label(
            banner,
            text="  ⛓  BLOCKCHAIN  +  MERKLE TREE  EXPLORER",
            bg="#010409", fg=FG_BLUE, font=("Segoe UI", 14, "bold"),
        ).pack(side="left", padx=12)
        tk.Label(
            banner,
            text="Data Structures Project  •  SHA-256  •  Python",
            bg="#010409", fg=FG_DIM, font=("Segoe UI", 9),
        ).pack(side="right", padx=12)

        # ── Notebook (tabs) ─────────────────────────────────────────
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Dark.TNotebook",
            background=BG_DARK, borderwidth=0,
        )
        style.configure(
            "Dark.TNotebook.Tab",
            background=BG_PANEL, foreground=FG_DIM,
            padding=[14, 8], font=FONT_BOLD, borderwidth=0,
        )
        style.map(
            "Dark.TNotebook.Tab",
            background=[("selected", BG_CARD)],
            foreground=[("selected", FG_PRIMARY)],
        )

        nb = ttk.Notebook(self, style="Dark.TNotebook")
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        self._tab_transactions(nb)
        self._tab_merkle(nb)
        self._tab_block_info(nb)
        self._tab_blockchain(nb)
        self._tab_proof(nb)

    # ── Tab 1: Transactions ──────────────────────────────────────────

    def _tab_transactions(self, nb):
        tab = tk.Frame(nb, bg=BG_DARK)
        nb.add(tab, text="  📝 Transactions  ")

        # Left — input
        left = tk.Frame(tab, bg=BG_DARK, width=420)
        left.pack(side="left", fill="y", padx=(12, 6), pady=12)
        left.pack_propagate(False)

        section_label(left, "Transaction Input").pack(fill="x")

        c = card_frame(left)
        c.pack(fill="x", pady=4)
        tk.Label(c, text="Enter transaction:", bg=BG_CARD,
                 fg=FG_DIM, font=FONT_LABEL).pack(anchor="w", padx=10, pady=(8, 2))
        self.tx_entry = tk.Entry(
            c, bg=BG_INPUT, fg=FG_PRIMARY, insertbackground=FG_PRIMARY,
            font=FONT_MONO, relief="flat", bd=6,
        )
        self.tx_entry.pack(fill="x", padx=10, pady=(0, 8), ipady=4)
        self.tx_entry.bind("<Return>", lambda e: self._add_transaction())

        btn_row = tk.Frame(c, bg=BG_CARD)
        btn_row.pack(fill="x", padx=10, pady=(0, 10))
        styled_button(btn_row, "➕  Add Transaction",
                      self._add_transaction, color="#1f6feb").pack(side="left", padx=(0, 6))
        styled_button(btn_row, "🗑  Clear All",
                      self._clear_transactions, color="#6e3030", width=12).pack(side="left")

        section_label(left, "Pending Transactions").pack(fill="x", pady=(16, 0))
        self.tx_listbox = tk.Listbox(
            left, bg=BG_INPUT, fg=FG_PRIMARY, font=FONT_MONO,
            selectbackground=FG_BLUE, selectforeground=BG_DARK,
            relief="flat", bd=4, activestyle="none",
            highlightthickness=0,
        )
        self.tx_listbox.pack(fill="both", expand=True, pady=4)

        btn_row2 = tk.Frame(left, bg=BG_DARK)
        btn_row2.pack(fill="x", pady=4)
        styled_button(btn_row2, "🌳  Build Merkle Tree",
                      self._build_tree, color="#2d6a4f").pack(side="left", padx=(0, 6))
        styled_button(btn_row2, "📦  Create Block",
                      self._create_block, color="#3a1a6e", width=14).pack(side="left")

        # Right — tx hash display
        right = tk.Frame(tab, bg=BG_DARK)
        right.pack(side="left", fill="both", expand=True, padx=(6, 12), pady=12)

        section_label(right, "Transaction Hashes (SHA-256)").pack(fill="x")
        self.tx_hash_display = mono_text(right, height=28)
        self.tx_hash_display.pack(fill="both", expand=True)

        # Colour tags
        for w in [self.tx_hash_display]:
            w.tag_config("hash",  foreground=FG_YELLOW)
            w.tag_config("label", foreground=FG_BLUE)
            w.tag_config("ok",    foreground=FG_GREEN)
            w.tag_config("err",   foreground=FG_RED)

    # ── Tab 2: Merkle Tree ───────────────────────────────────────────

    def _tab_merkle(self, nb):
        tab = tk.Frame(nb, bg=BG_DARK)
        nb.add(tab, text="  🌳 Merkle Tree  ")

        # Top — canvas
        top = tk.Frame(tab, bg=BG_DARK)
        top.pack(fill="both", expand=True, padx=12, pady=(12, 4))

        section_label(top, "Merkle Tree Visualisation").pack(fill="x")
        canvas_frame = card_frame(top)
        canvas_frame.pack(fill="both", expand=True)

        self.tree_canvas = tk.Canvas(
            canvas_frame, bg="#010409", highlightthickness=0,
        )
        hbar = tk.Scrollbar(canvas_frame, orient="horizontal",
                            command=self.tree_canvas.xview)
        vbar = tk.Scrollbar(canvas_frame, orient="vertical",
                            command=self.tree_canvas.yview)
        self.tree_canvas.configure(xscrollcommand=hbar.set,
                                   yscrollcommand=vbar.set)
        vbar.pack(side="right", fill="y")
        hbar.pack(side="bottom", fill="x")
        self.tree_canvas.pack(fill="both", expand=True)

        # Bottom — build log
        bottom = tk.Frame(tab, bg=BG_DARK, height=200)
        bottom.pack(fill="x", padx=12, pady=(0, 12))
        bottom.pack_propagate(False)

        section_label(bottom, "Step-by-Step Build Log").pack(fill="x")
        self.merkle_log = mono_text(bottom, height=9)
        self.merkle_log.pack(fill="both", expand=True)
        self.merkle_log.tag_config("step",  foreground=FG_YELLOW)
        self.merkle_log.tag_config("root",  foreground=FG_GREEN)
        self.merkle_log.tag_config("leaf",  foreground=FG_PURPLE)

    # ── Tab 3: Block Info ────────────────────────────────────────────

    def _tab_block_info(self, nb):
        tab = tk.Frame(nb, bg=BG_DARK)
        nb.add(tab, text="  📦 Block Info  ")

        # Left — latest block details
        left = tk.Frame(tab, bg=BG_DARK, width=480)
        left.pack(side="left", fill="y", padx=(12, 6), pady=12)
        left.pack_propagate(False)

        section_label(left, "Latest Block Details").pack(fill="x")
        self.block_detail = mono_text(left, height=32, width=56)
        self.block_detail.pack(fill="both", expand=True)
        self.block_detail.tag_config("key",   foreground=FG_BLUE)
        self.block_detail.tag_config("val",   foreground=FG_PRIMARY)
        self.block_detail.tag_config("hash",  foreground=FG_YELLOW)
        self.block_detail.tag_config("green", foreground=FG_GREEN)
        self.block_detail.tag_config("red",   foreground=FG_RED)

        # Right — merkle root highlight
        right = tk.Frame(tab, bg=BG_DARK)
        right.pack(side="left", fill="both", expand=True, padx=(6, 12), pady=12)

        section_label(right, "Merkle Root Spotlight").pack(fill="x")
        self.root_spotlight = tk.Label(
            right, text="(no block yet)",
            bg=BG_CARD, fg=FG_YELLOW,
            font=("Consolas", 11, "bold"),
            wraplength=640, justify="center",
            padx=16, pady=20,
        )
        self.root_spotlight.pack(fill="x", pady=4)

        section_label(right, "Full Transaction Hash List").pack(fill="x", pady=(12, 0))
        self.tx_full_hash = mono_text(right, height=22)
        self.tx_full_hash.pack(fill="both", expand=True)
        self.tx_full_hash.tag_config("hash",  foreground=FG_YELLOW)
        self.tx_full_hash.tag_config("label", foreground=FG_BLUE)

    # ── Tab 4: Blockchain View ───────────────────────────────────────

    def _tab_blockchain(self, nb):
        tab = tk.Frame(nb, bg=BG_DARK)
        nb.add(tab, text="  ⛓  Blockchain  ")

        # Button row
        btn_row = tk.Frame(tab, bg=BG_DARK)
        btn_row.pack(fill="x", padx=12, pady=(12, 4))
        styled_button(btn_row, "🔍  Validate Chain",
                      self._validate_chain, color="#1f6feb").pack(side="left", padx=(0, 8))
        styled_button(btn_row, "💾  Save",
                      self._save_chain, color="#2d6a4f", width=10).pack(side="left", padx=(0, 8))
        styled_button(btn_row, "📂  Load",
                      self._load_chain, color="#4a3000", width=10).pack(side="left", padx=(0, 8))
        styled_button(btn_row, "⚠  Tamper Block 1",
                      self._demo_tamper, color="#6e3030", width=16).pack(side="right")

        # Validation status banner
        self.validity_banner = tk.Label(
            tab, text="  ✅  Chain not yet validated",
            bg=BG_PANEL, fg=FG_DIM,
            font=FONT_BOLD, anchor="w", padx=10, pady=6,
        )
        self.validity_banner.pack(fill="x", padx=12)

        section_label(tab, "Full Blockchain").pack(fill="x", padx=12)
        self.chain_display = mono_text(tab, height=34)
        self.chain_display.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        # Tags for colour coding
        self.chain_display.tag_config("valid",   foreground=FG_GREEN)
        self.chain_display.tag_config("invalid", foreground=FG_RED,
                                      background="#2d0a0a")
        self.chain_display.tag_config("hash",    foreground=FG_YELLOW)
        self.chain_display.tag_config("label",   foreground=FG_BLUE)
        self.chain_display.tag_config("dim",     foreground=FG_DIM)

    # ── Tab 5: Merkle Proof ──────────────────────────────────────────

    def _tab_proof(self, nb):
        tab = tk.Frame(nb, bg=BG_DARK)
        nb.add(tab, text="  🔐 Merkle Proof  ")

        top = tk.Frame(tab, bg=BG_DARK)
        top.pack(fill="x", padx=12, pady=12)
        section_label(top, "Merkle Proof Verification").pack(fill="x")

        ctrl = card_frame(top)
        ctrl.pack(fill="x", pady=4)

        tk.Label(ctrl, text="Block index:", bg=BG_CARD,
                 fg=FG_DIM, font=FONT_LABEL).grid(row=0, column=0, padx=10, pady=8, sticky="w")
        self.proof_block_var = tk.StringVar(value="1")
        tk.Spinbox(
            ctrl, from_=0, to=9999, textvariable=self.proof_block_var,
            bg=BG_INPUT, fg=FG_PRIMARY, font=FONT_MONO,
            relief="flat", bd=4, width=8,
        ).grid(row=0, column=1, padx=6, pady=8)

        tk.Label(ctrl, text="Transaction index:", bg=BG_CARD,
                 fg=FG_DIM, font=FONT_LABEL).grid(row=0, column=2, padx=10, pady=8, sticky="w")
        self.proof_tx_var = tk.StringVar(value="0")
        tk.Spinbox(
            ctrl, from_=0, to=9999, textvariable=self.proof_tx_var,
            bg=BG_INPUT, fg=FG_PRIMARY, font=FONT_MONO,
            relief="flat", bd=4, width=8,
        ).grid(row=0, column=3, padx=6, pady=8)

        styled_button(ctrl, "🔐  Generate & Verify Proof",
                      self._verify_proof, color="#1f6feb", width=24
                      ).grid(row=0, column=4, padx=14, pady=8)

        bottom = tk.Frame(tab, bg=BG_DARK)
        bottom.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        section_label(bottom, "Proof Steps").pack(fill="x")
        self.proof_display = mono_text(bottom, height=34)
        self.proof_display.pack(fill="both", expand=True)
        self.proof_display.tag_config("valid",   foreground=FG_GREEN)
        self.proof_display.tag_config("invalid", foreground=FG_RED)
        self.proof_display.tag_config("step",    foreground=FG_YELLOW)
        self.proof_display.tag_config("hash",    foreground=FG_PURPLE)

    # ------------------------------------------------------------------
    # Event Handlers
    # ------------------------------------------------------------------

    def _add_transaction(self):
        tx = self.tx_entry.get().strip()
        if not tx:
            messagebox.showwarning("Empty Input", "Transaction cannot be empty.")
            return
        if tx in self.pending_txs:
            messagebox.showwarning("Duplicate", f"'{tx}' already in list.")
            return
        self.pending_txs.append(tx)
        self.tx_listbox.insert("end", f"  [{len(self.pending_txs)-1}]  {tx}")
        self.tx_entry.delete(0, "end")
        self._update_tx_hash_display()

    def _clear_transactions(self):
        self.pending_txs.clear()
        self.tx_listbox.delete(0, "end")
        clear_text(self.tx_hash_display)
        clear_text(self.merkle_log)
        self.tree_canvas.delete("all")

    def _update_tx_hash_display(self):
        import hashlib
        clear_text(self.tx_hash_display)
        for i, tx in enumerate(self.pending_txs):
            h = hashlib.sha256(tx.encode()).hexdigest()
            append_text(self.tx_hash_display, f"[{i}] ", "label")
            append_text(self.tx_hash_display, f"{tx}\n", "val" if hasattr(self.tx_hash_display, 'tag_config') else None)
            append_text(self.tx_hash_display, f"     SHA-256: {h}\n\n", "hash" if True else None)

    def _build_tree(self):
        if not self.pending_txs:
            messagebox.showwarning("No Transactions", "Add at least one transaction first.")
            return
        from merkle_tree import MerkleTree
        tree = MerkleTree(self.pending_txs)

        # Show log
        clear_text(self.merkle_log)
        for line in tree.build_log:
            if "Merkle Root" in line:
                append_text(self.merkle_log, line + "\n", "root")
            elif "sha256" in line.lower() or "Leaf" in line:
                append_text(self.merkle_log, line + "\n", "step")
            elif "Leaf" in line:
                append_text(self.merkle_log, line + "\n", "leaf")
            else:
                append_text(self.merkle_log, line + "\n")

        # Draw tree on canvas
        self._draw_tree(tree)
        messagebox.showinfo("Merkle Tree", f"Tree built!\nMerkle Root:\n{tree.merkle_root}")

    def _draw_tree(self, tree):
        """Draw the Merkle Tree on the canvas using level-order data."""
        self.tree_canvas.delete("all")
        levels = tree.get_level_data()   # root first
        if not levels:
            return

        NODE_W  = 170
        NODE_H  = 52
        V_GAP   = 70
        H_PAD   = 20
        RADIUS  = 6

        num_levels = len(levels)
        # Canvas width based on widest level
        max_nodes = max(len(lv) for lv in levels)
        canvas_w  = max(900, max_nodes * (NODE_W + H_PAD) + H_PAD)
        canvas_h  = num_levels * (NODE_H + V_GAP) + V_GAP
        self.tree_canvas.config(scrollregion=(0, 0, canvas_w, canvas_h))

        node_centers = {}   # (level_idx, node_idx) → (cx, cy)

        for li, level in enumerate(levels):
            n = len(level)
            total_w = n * NODE_W + (n - 1) * H_PAD
            start_x = (canvas_w - total_w) / 2
            cy = V_GAP + li * (NODE_H + V_GAP) + NODE_H // 2

            for ni, node_data in enumerate(level):
                cx = start_x + ni * (NODE_W + H_PAD) + NODE_W // 2
                node_centers[(li, ni)] = (cx, cy)

        # Draw edges first (so nodes render on top)
        for li, level in enumerate(levels[:-1]):   # skip last (leaves)
            next_level = levels[li + 1]
            n_curr = len(level)
            n_next = len(next_level)
            for ni in range(n_curr):
                if (li, ni) not in node_centers:
                    continue
                cx, cy = node_centers[(li, ni)]
                # Each node at level li corresponds to two children at li+1
                left_child  = ni * 2
                right_child = ni * 2 + 1
                for child_idx in [left_child, right_child]:
                    if child_idx < n_next and (li + 1, child_idx) in node_centers:
                        ccx, ccy = node_centers[(li + 1, child_idx)]
                        self.tree_canvas.create_line(
                            cx, cy + NODE_H // 2,
                            ccx, ccy - NODE_H // 2,
                            fill=BORDER, width=2,
                        )

        # Draw nodes
        for li, level in enumerate(levels):
            for ni, node_data in enumerate(level):
                if (li, ni) not in node_centers:
                    continue
                cx, cy = node_centers[(li, ni)]
                x0, y0 = cx - NODE_W // 2, cy - NODE_H // 2
                x1, y1 = cx + NODE_W // 2, cy + NODE_H // 2

                fill = "#0d2a1e" if node_data["is_leaf"] else "#0a1628"
                outline = FG_GREEN if node_data["is_leaf"] else FG_BLUE
                if li == 0:   # root
                    fill, outline = "#1a0d28", FG_PURPLE

                self.tree_canvas.create_rectangle(
                    x0 + RADIUS, y0, x1 - RADIUS, y1,
                    fill=fill, outline=outline, width=1,
                )
                self.tree_canvas.create_rectangle(
                    x0, y0 + RADIUS, x1, y1 - RADIUS,
                    fill=fill, outline=fill, width=0,
                )

                # Label
                label = ""
                if node_data["is_leaf"] and node_data["data"]:
                    label = node_data["data"][:18]
                    self.tree_canvas.create_text(
                        cx, cy - 10, text=f"TX: {label}",
                        fill=FG_GREEN, font=("Consolas", 8, "bold"),
                    )
                elif li == 0:
                    self.tree_canvas.create_text(
                        cx, cy - 10, text="ROOT",
                        fill=FG_PURPLE, font=("Consolas", 8, "bold"),
                    )

                h_short = node_data["hash"][:20] + "…"
                self.tree_canvas.create_text(
                    cx, cy + 8, text=h_short,
                    fill=FG_YELLOW, font=("Consolas", 8),
                )

    def _create_block(self):
        if not self.pending_txs:
            messagebox.showwarning("No Transactions", "Add transactions first.")
            return
        try:
            block = self.blockchain.add_block(list(self.pending_txs))
            self.current_block = block
            self._update_block_info_tab(block)
            self._refresh_blockchain_view()
            self._draw_tree(block.tree)
            clear_text(self.merkle_log)
            for line in block.get_merkle_build_log():
                append_text(self.merkle_log, line + "\n",
                            "root" if "Merkle Root" in line else "step")
            self.pending_txs.clear()
            self.tx_listbox.delete(0, "end")
            clear_text(self.tx_hash_display)
            messagebox.showinfo("Block Created",
                                f"Block #{block.index} added to chain!\nHash: {block.hash[:24]}…")
        except ValueError as e:
            messagebox.showerror("Error", str(e))

    def _update_block_info_tab(self, block: Block):
        clear_text(self.block_detail)
        clear_text(self.tx_full_hash)

        pairs = [
            ("Index",         str(block.index)),
            ("Timestamp",     block.timestamp),
            ("Transactions",  str(len(block.transactions))),
            ("Merkle Root",   block.merkle_root),
            ("Previous Hash", block.previous_hash),
            ("Block Hash",    block.hash),
            ("Nonce",         str(block.nonce)),
        ]
        for key, val in pairs:
            append_text(self.block_detail, f"{key:<16}: ", "key")
            tag = "hash" if "Hash" in key or "Root" in key else "val"
            append_text(self.block_detail, val + "\n", tag)

        append_text(self.block_detail, "\n── Transactions ──\n", "label")
        for i, tx in enumerate(block.transactions):
            append_text(self.block_detail, f"  [{i}] {tx}\n", "val")

        # Spotlight
        self.root_spotlight.config(text=block.merkle_root)

        # Full hash list
        import hashlib
        for i, tx in enumerate(block.transactions):
            h = hashlib.sha256(tx.encode()).hexdigest()
            append_text(self.tx_full_hash, f"[{i}] ", "label")
            append_text(self.tx_full_hash, f"{tx}\n     ", "")
            append_text(self.tx_full_hash, f"{h}\n\n", "hash")

    def _refresh_blockchain_view(self, invalid_indices=None):
        invalid_indices = invalid_indices or []
        clear_text(self.chain_display)
        for block in self.blockchain.chain:
            is_invalid = block.index in invalid_indices
            tag = "invalid" if is_invalid else "valid"
            prefix = "❌  INVALID  " if is_invalid else "✅  "

            append_text(self.chain_display,
                        f"\n{prefix}Block #{block.index}", tag)
            append_text(self.chain_display,
                        f"  ({len(block.transactions)} tx)\n", "dim")
            append_text(self.chain_display, "  Timestamp   : ", "label")
            append_text(self.chain_display, block.timestamp + "\n", "dim")
            append_text(self.chain_display, "  Merkle Root : ", "label")
            append_text(self.chain_display, block.merkle_root[:40] + "…\n", "hash")
            append_text(self.chain_display, "  Prev Hash   : ", "label")
            append_text(self.chain_display, block.previous_hash[:40] + "…\n", "hash")
            append_text(self.chain_display, "  Block Hash  : ", "label")
            append_text(self.chain_display, block.hash[:40] + "…\n", "hash")
            append_text(self.chain_display, "  " + "─" * 68 + "\n", "dim")

    def _validate_chain(self):
        is_valid, bad_indices = self.blockchain.validate_chain()
        self._refresh_blockchain_view(invalid_indices=bad_indices)
        if is_valid:
            self.validity_banner.config(
                text="  ✅  All blocks are VALID — chain integrity confirmed.",
                bg="#0d2a1e", fg=FG_GREEN,
            )
            messagebox.showinfo("Validation", "✅ Blockchain is VALID!")
        else:
            self.validity_banner.config(
                text=f"  ❌  INVALID blocks detected at indices: {bad_indices}",
                bg="#2d0a0a", fg=FG_RED,
            )
            messagebox.showerror(
                "Tamper Detected",
                f"❌ Chain is INVALID!\nInvalid blocks at: {bad_indices}",
            )

    def _save_chain(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialfile="blockchain_data.json",
        )
        if path:
            self.blockchain.save(path)
            messagebox.showinfo("Saved", f"Blockchain saved to:\n{path}")

    def _load_chain(self):
        path = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if not path:
            return
        try:
            self.blockchain = Blockchain.load(path)
            self._refresh_blockchain_view()
            self.validity_banner.config(
                text="  ℹ  Blockchain loaded — run Validate to check integrity.",
                bg=BG_PANEL, fg=FG_DIM,
            )
            messagebox.showinfo("Loaded",
                                f"Blockchain loaded!\n{len(self.blockchain)} block(s).")
        except (FileNotFoundError, ValueError, Exception) as e:
            messagebox.showerror("Load Error", str(e))

    def _demo_tamper(self):
        if len(self.blockchain.chain) < 2:
            messagebox.showwarning("Tamper Demo",
                                   "Add at least one block beyond genesis first.")
            return
        self.blockchain.tamper_block(1, ["💀 TAMPERED DATA 💀"])
        messagebox.showwarning(
            "Tamper Demo",
            "Block #1 has been tampered!\nNow click 'Validate Chain' to detect it.",
        )

    def _verify_proof(self):
        try:
            b_idx = int(self.proof_block_var.get())
            t_idx = int(self.proof_tx_var.get())
        except ValueError:
            messagebox.showerror("Error", "Enter valid integer indices.")
            return

        if b_idx < 0 or b_idx >= len(self.blockchain.chain):
            messagebox.showerror("Error", f"Block index {b_idx} out of range.")
            return

        block = self.blockchain.chain[b_idx]
        if t_idx < 0 or t_idx >= len(block.transactions):
            messagebox.showerror("Error",
                                 f"Transaction index {t_idx} out of range for block {b_idx}.")
            return

        tx    = block.transactions[t_idx]
        proof = block.generate_merkle_proof(t_idx)
        is_valid, step_log = block.verify_merkle_proof(tx, proof, block.merkle_root)

        clear_text(self.proof_display)
        append_text(self.proof_display,
                    f"Block #{b_idx} — Transaction [{t_idx}]: {tx}\n\n", "step")
        append_text(self.proof_display, "── Proof path ──\n", "step")
        for i, p in enumerate(proof):
            append_text(self.proof_display,
                        f"  Step {i+1}: {p['direction'].upper()} sibling  ", "step")
            append_text(self.proof_display, p["hash"][:24] + "…\n", "hash")

        append_text(self.proof_display, "\n── Verification ──\n", "step")
        for line in step_log:
            tag = "valid" if "VALID" in line else ("invalid" if "INVALID" in line else "step")
            append_text(self.proof_display, line + "\n", tag)
