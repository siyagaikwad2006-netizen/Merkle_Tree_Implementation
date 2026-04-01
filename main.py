"""
main.py
=======
Entry point for the Blockchain + Merkle Tree Explorer.

Run:
    python main.py

Optionally run the built-in test suite:
    python main.py --test
"""

import sys
import os

# Make sure the project directory is on the path
sys.path.insert(0, os.path.dirname(__file__))


def run_tests():
    """
    Lightweight test suite — covers:
      1. Normal block creation + validation
      2. Tamper detection
      3. Empty input guard
      4. Odd-transaction Merkle Tree
      5. Merkle Proof round-trip
      6. Save / Load round-trip
      7. Invalid JSON load guard
    """
    import tempfile, json
    from merkle_tree import MerkleTree
    from block import Block
    from blockchain import Blockchain

    PASS = "  ✅ PASS"
    FAIL = "  ❌ FAIL"

    print("\n" + "=" * 60)
    print("  BLOCKCHAIN PROJECT — TEST SUITE")
    print("=" * 60)

    # ── Test 1: Blockchain builds and validates cleanly ──────────
    print("\n[1] Build chain & validate …")
    bc = Blockchain()
    bc.add_block(["Alice → Bob: 10 BTC", "Carol → Dave: 5 BTC"])
    bc.add_block(["Eve → Frank: 2 BTC"])
    ok, bad = bc.validate_chain()
    print(PASS if (ok and bad == []) else FAIL,
          f"valid={ok}, bad_blocks={bad}")

    # ── Test 2: Tamper detection ──────────────────────────────────
    print("\n[2] Tamper detection …")
    bc2 = Blockchain()
    bc2.add_block(["Legit TX 1", "Legit TX 2"])
    bc2.tamper_block(1, ["HACKED"])
    ok2, bad2 = bc2.validate_chain()
    print(PASS if (not ok2 and 1 in bad2) else FAIL,
          f"valid={ok2}, tampered_blocks={bad2}")

    # ── Test 3: Empty transaction guard ──────────────────────────
    print("\n[3] Empty transactions guard …")
    bc3 = Blockchain()
    try:
        bc3.add_block([])
        print(FAIL, "Should have raised ValueError")
    except ValueError:
        print(PASS, "ValueError raised correctly")

    # ── Test 4: Odd-count Merkle Tree ─────────────────────────────
    print("\n[4] Odd-count Merkle Tree (3 leaves) …")
    mt = MerkleTree(["TX_A", "TX_B", "TX_C"])
    print(PASS if mt.merkle_root else FAIL,
          f"root={mt.merkle_root[:16]}…")

    # ── Test 5: Merkle Proof round-trip ───────────────────────────
    print("\n[5] Merkle Proof verification …")
    txs  = ["Alice→Bob:1", "Bob→Carol:2", "Carol→Dave:3", "Dave→Eve:4"]
    mt5  = MerkleTree(txs)
    for i, tx in enumerate(txs):
        proof   = mt5.generate_proof(i)
        valid, _ = mt5.verify_proof(tx, proof, mt5.merkle_root)
        print(PASS if valid else FAIL, f"  tx[{i}]='{tx}'")

    # ── Test 6: Save & Load ───────────────────────────────────────
    print("\n[6] Save & Load round-trip …")
    bc6 = Blockchain()
    bc6.add_block(["Saved TX 1", "Saved TX 2"])
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        path = f.name
    bc6.save(path)
    bc6_loaded = Blockchain.load(path)
    ok6, _ = bc6_loaded.validate_chain()
    same_hashes = all(
        bc6.chain[i].hash == bc6_loaded.chain[i].hash
        for i in range(len(bc6.chain))
    )
    print(PASS if (ok6 and same_hashes) else FAIL,
          f"valid={ok6}, hashes_match={same_hashes}")
    os.unlink(path)

    # ── Test 7: Invalid JSON load ─────────────────────────────────
    print("\n[7] Invalid JSON load guard …")
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False
    ) as f:
        json.dump({"garbage": True}, f)
        bad_path = f.name
    try:
        Blockchain.load(bad_path)
        print(FAIL, "Should have raised ValueError")
    except ValueError:
        print(PASS, "ValueError raised for bad JSON structure")
    finally:
        os.unlink(bad_path)

    print("\n" + "=" * 60)
    print("  All tests complete.")
    print("=" * 60 + "\n")


def run_gui():
    from gui import BlockchainApp
    app = BlockchainApp()
    app.mainloop()


if __name__ == "__main__":
    if "--test" in sys.argv:
        run_tests()
    else:
        run_gui()
