"""Checks that a dataset is sound. Reads only the finished file, never the simulator's memory."""
import sqlite3
from collections import defaultdict

ZERO_ROWS = {
    "every reference points to an existing row": "SELECT * FROM pragma_foreign_key_check",
    "every location code matches its aisle, level and bin":
        "SELECT 1 FROM locations WHERE aisle IS NOT NULL AND location_code <> printf('%03d-%02d-%04d', aisle, rack_level, bin)",
    "no quantity is negative": "SELECT 1 FROM transactions WHERE quantity < 0 UNION ALL SELECT 1 FROM inventory WHERE quantity <= 0",
    "transactions are numbered in time order": """SELECT 1 FROM (SELECT transaction_at, LAG(transaction_at) OVER (ORDER BY transaction_id) p
        FROM transactions) WHERE p > transaction_at""",
    "picked quantities equal the PICK transactions": """SELECT 1 FROM order_lines ol LEFT JOIN (SELECT order_line_id, SUM(quantity) q
        FROM transactions WHERE transaction_type = 'PICK' GROUP BY 1) t USING (order_line_id) WHERE ol.qty_picked <> COALESCE(t.q, 0)""",
    "nobody gets more than they ordered": "SELECT 1 FROM order_lines WHERE qty_picked > qty_ordered",
    "shipped orders shipped what was picked": """SELECT 1 FROM order_lines ol JOIN orders o USING (order_id) LEFT JOIN
        (SELECT order_line_id, SUM(quantity) q FROM transactions WHERE transaction_type = 'SHIP' GROUP BY 1) t USING (order_line_id)
        WHERE COALESCE(t.q, 0) <> CASE WHEN o.order_status = 'SHIPPED' THEN ol.qty_picked ELSE 0 END""",
    "received quantities equal the RECEIVE transactions": """SELECT 1 FROM (SELECT inbound_id, item_id, SUM(COALESCE(qty_received, 0)) q
        FROM inbound_lines GROUP BY 1, 2) l LEFT JOIN (SELECT inbound_id, item_id, SUM(quantity) q FROM transactions
        WHERE transaction_type = 'RECEIVE' GROUP BY 1, 2) t USING (inbound_id, item_id) WHERE l.q <> COALESCE(t.q, 0)""",
    "orders move forward in time": """SELECT 1 FROM orders WHERE pick_started_at < created_at OR picked_at < pick_started_at OR shipped_at < picked_at
        OR (order_status = 'SHIPPED') <> (shipped_at IS NOT NULL)""",
    "nobody works on a day they were not clocked in": """SELECT 1 FROM transactions t LEFT JOIN shifts s ON s.user_id = t.user_id
        AND s.shift_date = date(t.transaction_at) WHERE t.user_id <> 1 AND (s.shift_id IS NULL OR t.transaction_at < s.clock_in)""",
    "nothing sits in a location that was blocked all along": """SELECT 1 FROM transactions t JOIN locations l ON l.location_code = t.to_location
        WHERE l.is_blocked = 1 AND l.block_reason <> 'QUALITY_HOLD'""",
    "goods are in the right zone": """SELECT 1 FROM v_stock v JOIN items i USING (sku) WHERE v.zone <> 'FLOOR' AND v.zone <> i.storage_class
        AND NOT (i.storage_class = 'SHELVING' AND v.zone = 'PALLET')""",
    "no two items share a rack location": "SELECT 1 FROM v_stock WHERE zone <> 'FLOOR' GROUP BY location_code HAVING COUNT(DISTINCT sku) > 1",
    "nothing happens after the data ends": """SELECT 1 FROM transactions WHERE transaction_at > (SELECT info_value FROM dataset_info WHERE info_key = 'last_moment')""",
    "expired stock is never picked": """SELECT 1 FROM transactions t JOIN (SELECT item_id, lot_number, MIN(expiry_date) e FROM inbound_lines
        WHERE lot_number IS NOT NULL GROUP BY 1, 2) l USING (item_id, lot_number) WHERE t.transaction_type = 'PICK' AND date(t.transaction_at) >= l.e""",
}


def audit(path):
    """Returns a list of (check, number of problems)."""
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        results = [(name, con.execute(f"SELECT COUNT(*) FROM ({sql})").fetchone()[0]) for name, sql in ZERO_ROWS.items()]
        stock, below, wrong_counts = defaultdict(int), 0, 0
        for item, lot, src, dst, qty, expected in con.execute(
                "SELECT item_id, lot_number, from_location, to_location, quantity, expected_qty FROM transactions ORDER BY transaction_id"):
            if expected is not None:
                wrong_counts += stock[src, item, lot] != expected
                continue
            if src:
                stock[src, item, lot] -= qty
                below += stock[src, item, lot] < 0
            if dst:
                stock[dst, item, lot] += qty
        left = {k: v for k, v in stock.items() if v}
        inventory = defaultdict(int)
        for loc, item, lot, qty in con.execute("SELECT location_code, item_id, lot_number, quantity FROM inventory"):
            inventory[loc, item, lot] += qty
        results += [("stock never drops below zero while replaying the log", below),
                    ("counts expected exactly what the log says", wrong_counts),
                    ("inventory equals the replayed log", len(set(left.items()) ^ set(inventory.items())))]
        return results
    finally:
        con.close()
