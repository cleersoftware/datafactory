"""Practice questions about one dataset, from counting rows to several CTEs.

Each template below names real things from the dataset (an order, a person, a day), picked with the dataset's
seed: the same dataset always asks the same questions, another seed asks about other orders and people.
The answers are never typed in here. They come from running the query on the dataset itself.

Add a question: copy a q(...) block.
    pick    a query that lists candidates. Its columns can be used as {name} in the text and :name in the answer
    times   how many versions to make, each with another candidate
    answer  a query that returns one row, with one column per field
    fields  "Label:kind" with kind int, dec1, dec2, text, date or time
    maybe   True when a tiny dataset may have no answer. Then the question is left out
    clean   True when data-entry mistakes in the item master would make the answer unfair
"""
import calendar
import random
import re

LEVELS = ["Warm-up", "Easy", "Medium", "Hard", "Expert"]
TOPICS = ["Items", "Locations", "People", "Orders", "Deliveries", "Stock", "Transactions", "Money"]
TEMPLATES = []


def q(key, level, topic, ask, answer, fields, hint, pick=None, times=1, clean=False, maybe=False):
    TEMPLATES.append({"key": key, "level": level, "topic": topic, "ask": " ".join(ask.split()), "answer": answer.strip(),
                      "fields": [dict(zip(("label", "kind"), f.rsplit(":", 1))) for f in fields.split("|")],
                      "hint": hint, "pick": pick, "times": times, "clean": clean, "maybe": maybe})


# ---------------------------------------------------------------- candidates, shared by many questions
FULL_DAY = "(SELECT date(MAX(transaction_at)) FROM transactions)"     # the last day stops at 15:00, so leave it out
DAY = f"SELECT DISTINCT shift_date AS day FROM shifts WHERE shift_date < {FULL_DAY} ORDER BY 1"
SHIP_DAY = f"SELECT DISTINCT date(actual_departure) AS day FROM shipments WHERE date(actual_departure) < {FULL_DAY} ORDER BY 1"
MONTH = "SELECT strftime('%Y-%m', shift_date) AS month FROM shifts GROUP BY 1 HAVING COUNT(DISTINCT shift_date) >= 5 ORDER BY 1"
CLIENT = "SELECT client_id, client_name, client_code FROM clients WHERE client_id IN (SELECT client_id FROM items) ORDER BY 1"
BIG_ORDER = """SELECT order_id, order_number FROM orders o WHERE order_id >= :start AND order_status = 'SHIPPED' AND picked_at > pick_started_at
               AND (SELECT COUNT(*) FROM order_lines l WHERE l.order_id = o.order_id) >= 4 ORDER BY order_id LIMIT 40"""
PICKER = """SELECT u.user_id, u.username FROM users u JOIN shifts s ON s.user_id = u.user_id WHERE u.user_role = 'PICKER' AND s.clock_out IS NOT NULL
            GROUP BY 1, 2 HAVING COUNT(*) >= 4 ORDER BY 1"""
PICKER_DAY = f"""SELECT s.user_id, u.username, s.shift_date AS day FROM shifts s JOIN users u ON u.user_id = s.user_id
                 WHERE s.shift_id IN (SELECT x.shift_id FROM shifts x JOIN users y ON y.user_id = x.user_id WHERE y.user_role = 'PICKER'
                                      AND x.shift_date < {FULL_DAY} ORDER BY x.shift_id * 7919 % 1009, x.shift_id LIMIT 200)
                 AND EXISTS (SELECT 1 FROM transactions t WHERE t.user_id = s.user_id AND t.transaction_type = 'PICK'
                             AND t.transaction_at >= s.shift_date AND t.transaction_at < date(s.shift_date, '+1 day') LIMIT 1 OFFSET 10)
                 ORDER BY s.shift_id"""
SOLD_ITEM = "SELECT item_id, sku FROM items i WHERE (SELECT COUNT(*) FROM order_lines l WHERE l.item_id = i.item_id) >= 5 AND item_id IN (SELECT item_id FROM inventory) ORDER BY 1"

# ================================================================ 1. warm-up: one table
q("items-count", 1, "Items", "How many SKUs are in the item master?", "SELECT COUNT(*) FROM items", "SKUs:int", "Every row in items is one SKU.")
q("fragile", 1, "Items", "How many SKUs are fragile?", "SELECT COUNT(*) FROM items WHERE is_fragile = 1", "SKUs:int", "Yes/no columns hold 1 or 0.", clean=True)
q("storage-class", 1, "Items", "How many SKUs have storage class {cls}?", "SELECT COUNT(*) FROM items WHERE storage_class = :cls", "SKUs:int",
  "Text goes in single quotes.", "SELECT DISTINCT storage_class AS cls FROM items ORDER BY 1", 3)
q("sku-price", 1, "Items", "What is the selling price of SKU {sku}?", "SELECT unit_price FROM items WHERE item_id = :item_id", "Price in EUR:dec2",
  "Filter items on sku.", SOLD_ITEM, 2)
q("home-sku", 1, "Items", "Which SKU has {home_location} as its home location?", "SELECT sku FROM items WHERE item_id = :item_id", "SKU:text",
  "The column is home_location.", "SELECT item_id, home_location FROM items ORDER BY 1", 2)
q("dearest", 1, "Items", "Which SKU has the highest unit cost? If several do, give the first one alphabetically.",
  "SELECT sku FROM items ORDER BY unit_cost DESC, sku LIMIT 1", "SKU:text", "ORDER BY ... DESC and LIMIT 1.")
q("aisle-size", 1, "Locations", "How many locations does aisle {aisle} have, all levels together?", "SELECT COUNT(*) FROM locations WHERE aisle = :aisle",
  "Locations:int", "The aisle column is a plain number, without leading zeros.", "SELECT aisle FROM aisles ORDER BY 1", 2)
q("blocked", 1, "Locations", "How many locations are blocked?", "SELECT COUNT(*) FROM locations WHERE is_blocked = 1", "Locations:int", "Look at is_blocked.")
q("closed-aisles", 1, "Locations", "How many aisles are open?", "SELECT COUNT(*) FROM aisles WHERE is_open = 1", "Aisles:int", "There is a table with one row per aisle.")
q("level-count", 1, "Locations", "How many racking locations are on level {n}?", "SELECT COUNT(*) FROM locations WHERE rack_level = :n", "Locations:int",
  "The column is called rack_level.", "SELECT DISTINCT rack_level AS n FROM locations WHERE rack_level IS NOT NULL ORDER BY 1", 2)
q("who-is", 1, "People", "What are the first and last name of user_id {user_id}?", "SELECT first_name, last_name FROM users WHERE user_id = :user_id",
  "First name:text|Last name:text", "Filter users on user_id.", "SELECT user_id FROM users WHERE user_id > 1 ORDER BY 1", 3)
q("role-count", 1, "People", "How many users have the role {role}, including people who left?", "SELECT COUNT(*) FROM users WHERE user_role = :role", "Users:int",
  "The column is user_role.", "SELECT DISTINCT user_role AS role FROM users WHERE user_role <> 'SYSTEM' ORDER BY 1", 2)
q("on-shift", 1, "People", "How many different users clocked in on {day}?", "SELECT COUNT(DISTINCT user_id) FROM shifts WHERE shift_date = :day", "Users:int",
  "shifts has one row per person per day.", DAY, 3)
q("orders-on", 1, "Orders", "How many orders were created on {day}?", "SELECT COUNT(*) FROM orders WHERE date(created_at) = :day", "Orders:int",
  "date(created_at) cuts the time off.", DAY, 3)
q("shipped-on", 1, "Orders", "How many orders were shipped on {day}?", "SELECT COUNT(*) FROM orders WHERE date(shipped_at) = :day", "Orders:int",
  "Use shipped_at, not created_at.", SHIP_DAY, 3)
q("status-count", 1, "Orders", "How many orders have the status {status}?", "SELECT COUNT(*) FROM orders WHERE order_status = :status", "Orders:int",
  "The column is order_status.", "SELECT DISTINCT order_status AS status FROM orders ORDER BY 1", 2)
q("lines-of-id", 1, "Orders", "How many order lines does order_id {order_id} have?", "SELECT COUNT(*) FROM order_lines WHERE order_id = :order_id", "Lines:int",
  "One table is enough: order_lines.", BIG_ORDER, 2)
q("tx-type", 1, "Transactions", "How many {type} transactions are there?", "SELECT COUNT(*) FROM transactions WHERE transaction_type = :type", "Transactions:int",
  "Filter on transaction_type.", "SELECT DISTINCT transaction_type AS type FROM transactions ORDER BY 1", 3)
q("tx-first", 1, "Transactions", "On which date does the transaction log start?", "SELECT date(MIN(transaction_at)) FROM transactions", "Date:date", "MIN() works on timestamps too.")
q("status-inbound", 1, "Deliveries", "How many deliveries are still expected?", "SELECT COUNT(*) FROM inbound WHERE inbound_status = 'EXPECTED'", "Deliveries:int",
  "The status is EXPECTED.")
q("arrived-on", 1, "Deliveries", "How many trucks with deliveries arrived on {day}?", "SELECT COUNT(*) FROM inbound WHERE date(arrived_at) = :day", "Deliveries:int",
  "Look at arrived_at in inbound.", f"SELECT DISTINCT date(arrived_at) AS day FROM inbound WHERE date(arrived_at) < {FULL_DAY} ORDER BY 1", 2)
q("stock-units", 1, "Stock", "How many units are in stock in total?", "SELECT SUM(quantity) FROM inventory", "Units:int", "SUM the quantity in inventory.")
q("stock-locations", 1, "Stock", "How many different locations hold stock?", "SELECT COUNT(DISTINCT location_code) FROM inventory", "Locations:int",
  "A location can hold several lots, so count distinct codes.")
q("client-rate", 1, "Money", "What does {client_name} pay per location per day for storage?", "SELECT storage_rate FROM clients WHERE client_id = :client_id",
  "EUR:dec3", "The clients table holds the rates.", CLIENT, 2)

# ================================================================ 2. easy: joins and simple groups
q("order-lines", 2, "Orders", "How many order lines did order {order_number} contain?",
  "SELECT COUNT(*) FROM order_lines l JOIN orders o ON o.order_id = l.order_id WHERE o.order_number = :order_number", "Lines:int",
  "The order number is in orders, the lines are in order_lines.", BIG_ORDER, 3)
q("order-units", 2, "Orders", "How many units were picked for order {order_number}?",
  "SELECT SUM(l.qty_picked) FROM order_lines l JOIN orders o ON o.order_id = l.order_id WHERE o.order_number = :order_number", "Units:int",
  "Sum qty_picked over the lines.", BIG_ORDER, 2)
q("order-client", 2, "Orders", "Which client sold order {order_number}, and to which city was it sent?",
  """SELECT c.client_name, k.city FROM orders o JOIN clients c ON c.client_id = o.client_id JOIN customers k ON k.customer_id = o.customer_id
WHERE o.order_number = :order_number""", "Client:text|City:text", "Two joins from orders: to clients and to customers.", BIG_ORDER, 2)
q("order-picker", 2, "Orders", "Who picked order {order_number}, and how many minutes passed between the first and the last pick?",
  """SELECT u.username, ROUND((julianday(o.picked_at) - julianday(o.pick_started_at)) * 1440, 1)
FROM orders o JOIN users u ON u.user_id = o.picker_id WHERE o.order_number = :order_number""", "Username:text|Minutes, 1 decimal:dec1",
  "julianday(b) - julianday(a) is a number of days. A day has 1440 minutes.", BIG_ORDER, 3)
q("order-carrier", 2, "Orders", "Which carrier took order {order_number}?",
  "SELECT c.carrier_name FROM orders o JOIN carriers c ON c.carrier_id = o.carrier_id WHERE o.order_number = :order_number", "Carrier:text",
  "Join orders to carriers.", BIG_ORDER)
q("top-client", 2, "Orders", "Which client has the most orders, and how many? On a tie, the first name alphabetically.",
  "SELECT c.client_name, COUNT(*) AS n FROM orders o JOIN clients c ON c.client_id = o.client_id GROUP BY c.client_name ORDER BY n DESC, 1 LIMIT 1",
  "Client:text|Orders:int", "Group by client, order by the count.")
q("customer-orders", 2, "Orders", "How many orders did {customer_name} (customer_id {customer_id}) place?", "SELECT COUNT(*) FROM orders WHERE customer_id = :customer_id",
  "Orders:int", "Names can repeat, so filter on the id.",
  """SELECT k.customer_id, k.customer_name FROM customers k JOIN orders o ON o.customer_id = k.customer_id AND o.order_id < 3000
     GROUP BY 1, 2 HAVING COUNT(*) >= 2 ORDER BY 1 LIMIT 80""", 2)
q("short-lines", 2, "Orders", "How many lines on shipped orders were picked short (fewer units picked than ordered)?",
  "SELECT COUNT(*) FROM order_lines l JOIN orders o ON o.order_id = l.order_id WHERE o.order_status = 'SHIPPED' AND l.qty_picked < l.qty_ordered", "Lines:int",
  "Compare qty_picked with qty_ordered.")
q("express-share", 2, "Orders", "What percentage of all orders has priority EXPRESS?",
  "SELECT ROUND(100.0 * SUM(priority = 'EXPRESS') / COUNT(*), 1) FROM orders", "Percent, 1 decimal:dec1", "Write 100.0, not 100, or SQLite rounds the division down.")
q("best-seller", 2, "Items", "Which SKU of {client_name} is on the most order lines? On a tie, the first SKU alphabetically.",
  """SELECT i.sku, COUNT(*) AS n FROM order_lines l JOIN items i ON i.item_id = l.item_id WHERE i.client_id = :client_id
GROUP BY i.sku ORDER BY n DESC, i.sku LIMIT 1""", "SKU:text|Order lines:int", "Group order_lines by SKU.", CLIENT, 2)
q("sku-supplier", 2, "Items", "Who supplies SKU {sku}, and what is their lead time in days?",
  "SELECT s.supplier_name, s.lead_time_days FROM items i JOIN suppliers s ON s.supplier_id = i.supplier_id WHERE i.sku = :sku", "Supplier:text|Days:int",
  "Join items to suppliers.", SOLD_ITEM, 2)
q("never-ordered", 2, "Items", "How many SKUs were never ordered in this period?",
  "SELECT COUNT(*) FROM items i WHERE NOT EXISTS (SELECT 1 FROM order_lines l WHERE l.item_id = i.item_id)", "SKUs:int",
  "LEFT JOIN and look for NULL, or use NOT EXISTS.")
q("category-most", 2, "Items", "Which category has the most SKUs, and how many? On a tie, the first alphabetically.",
  "SELECT category, COUNT(*) AS n FROM items GROUP BY category ORDER BY n DESC, category LIMIT 1", "Category:text|SKUs:int", "GROUP BY category.", clean=True)
q("sku-stock", 2, "Stock", "How many units of SKU {sku} are in stock, over how many different locations?",
  """SELECT SUM(n.quantity), COUNT(DISTINCT n.location_code) FROM inventory n JOIN items i ON i.item_id = n.item_id WHERE i.sku = :sku""",
  "Units:int|Locations:int", "One SKU can sit in its pick location, in reserve and on the dock at once.", SOLD_ITEM, 3)
q("location-content", 2, "Stock", "Which SKU is stored in location {code}, and how many units?",
  "SELECT i.sku, SUM(n.quantity) FROM inventory n JOIN items i ON i.item_id = n.item_id WHERE n.location_code = :code GROUP BY i.sku",
  "SKU:text|Units:int", "Add the lots together if there is more than one.",
  "SELECT DISTINCT n.location_code AS code FROM inventory n JOIN locations l ON l.location_code = n.location_code WHERE l.aisle IS NOT NULL ORDER BY 1", 2)
q("stock-value", 2, "Money", "What is the stock of {client_name} worth, at cost?",
  "SELECT ROUND(SUM(n.quantity * i.unit_cost), 2) FROM inventory n JOIN items i ON i.item_id = n.item_id WHERE i.client_id = :client_id", "EUR, 2 decimals:dec2",
  "Multiply quantity by unit_cost, then sum.", CLIENT, 2)
q("order-value", 2, "Money", "What is order {order_number} worth, counting the units that were ordered?",
  "SELECT ROUND(SUM(l.qty_ordered * l.unit_price), 2) FROM order_lines l JOIN orders o ON o.order_id = l.order_id WHERE o.order_number = :order_number",
  "EUR, 2 decimals:dec2", "qty_ordered times unit_price, summed over the lines.", BIG_ORDER, 2)
q("inbound-units", 2, "Deliveries", "How many units were received on delivery {inbound_number}, and from which supplier?",
  """SELECT SUM(l.qty_received), s.supplier_name FROM inbound h JOIN inbound_lines l ON l.inbound_id = h.inbound_id
JOIN suppliers s ON s.supplier_id = h.supplier_id WHERE h.inbound_number = :inbound_number GROUP BY s.supplier_name""", "Units:int|Supplier:text",
  "inbound is the delivery, inbound_lines is what was on it.", "SELECT inbound_number FROM inbound WHERE inbound_status = 'COMPLETED' ORDER BY inbound_id", 3)
q("late-trucks", 2, "Deliveries", "How many deliveries arrived on a later day than expected?",
  "SELECT COUNT(*) FROM inbound WHERE date(arrived_at) > expected_date", "Deliveries:int", "Compare date(arrived_at) with expected_date.")
q("user-picks", 2, "People", "How many PICK transactions did {username} do on {day}, for how many different SKUs?",
  """SELECT COUNT(*), COUNT(DISTINCT t.item_id) FROM transactions t JOIN users u ON u.user_id = t.user_id
WHERE u.username = :username AND t.transaction_type = 'PICK' AND date(t.transaction_at) = :day""", "Picks:int|SKUs:int",
  "Join transactions to users, filter on type and day.", PICKER_DAY, 3)
q("days-worked", 2, "People", "On how many days did {username} work in {month_name}?",
  "SELECT COUNT(*) FROM shifts s JOIN users u ON u.user_id = s.user_id WHERE u.username = :username AND strftime('%Y-%m', s.shift_date) = :month", "Days:int",
  "strftime('%Y-%m', shift_date) gives the month.",
  """SELECT u.username, strftime('%Y-%m', s.shift_date) AS month FROM shifts s JOIN users u ON u.user_id = s.user_id GROUP BY 1, 2 HAVING COUNT(*) >= 3 ORDER BY 1, 2""", 2)
q("adjust-reasons", 2, "Transactions", "What is the most common reason for an ADJUST transaction, and how often does it occur? On a tie, the first alphabetically.",
  "SELECT reason_code, COUNT(*) AS n FROM transactions WHERE transaction_type = 'ADJUST' GROUP BY reason_code ORDER BY n DESC, 1 LIMIT 1", "Reason:text|Times:int",
  "Group by reason_code.", maybe=True)
q("busiest-type", 2, "Transactions", "How many units were moved by REPLENISH transactions on {day}?",
  "SELECT SUM(quantity) FROM transactions WHERE transaction_type = 'REPLENISH' AND date(transaction_at) = :day", "Units:int", "SUM(quantity) with two filters.",
  f"SELECT DISTINCT date(transaction_at) AS day FROM transactions WHERE transaction_type = 'REPLENISH' AND date(transaction_at) < {FULL_DAY} ORDER BY 1", 2)
q("free-reserve", 2, "Locations", "How many RESERVE locations are not blocked and hold no stock?",
  """SELECT COUNT(*) FROM locations l WHERE l.location_type = 'RESERVE' AND l.is_blocked = 0
AND NOT EXISTS (SELECT 1 FROM inventory n WHERE n.location_code = l.location_code)""", "Locations:int", "Locations without a match in inventory are empty.")
q("frozen-stock", 2, "Locations", "How many units are stuck in blocked locations?",
  "SELECT SUM(n.quantity) FROM inventory n JOIN locations l ON l.location_code = n.location_code WHERE l.is_blocked = 1", "Units:int",
  "Join inventory to locations on location_code.", maybe=True)

# ================================================================ 3. medium: dates, times, HAVING, subqueries
q("hours-month", 3, "People", """What are the first and last name of user_id {user_id}, and how many hours did they work in {month_name}?
  Take the breaks off, and skip a shift that has no clock_out.""",
  """SELECT u.first_name, u.last_name, ROUND(SUM((julianday(s.clock_out) - julianday(s.clock_in)) * 24 - s.break_minutes / 60.0), 1)
FROM shifts s JOIN users u ON u.user_id = s.user_id
WHERE u.user_id = :user_id AND strftime('%Y-%m', s.shift_date) = :month AND s.clock_out IS NOT NULL
GROUP BY u.user_id""", "First name:text|Last name:text|Hours, 1 decimal:dec1", "Days times 24 gives hours. break_minutes / 60.0 comes off each shift.",
  "SELECT user_id, strftime('%Y-%m', shift_date) AS month FROM shifts WHERE clock_out IS NOT NULL GROUP BY 1, 2 HAVING COUNT(*) >= 3 ORDER BY 1, 2", 4)
q("first-pick", 3, "People", "At what time was the first pick of {username} on {day}, and at what time the last one? Answer as HH:MM.",
  """SELECT strftime('%H:%M', MIN(t.transaction_at)), strftime('%H:%M', MAX(t.transaction_at)) FROM transactions t JOIN users u ON u.user_id = t.user_id
WHERE u.username = :username AND t.transaction_type = 'PICK' AND date(t.transaction_at) = :day""", "First:time|Last:time", "MIN and MAX of transaction_at, then strftime('%H:%M', ...).",
  PICKER_DAY, 2)
q("part-time-cost", 3, "People", "What did the clocked hours on {day} cost? Use hourly_cost, and take the breaks off.",
  """SELECT ROUND(SUM(((julianday(s.clock_out) - julianday(s.clock_in)) * 24 - s.break_minutes / 60.0) * u.hourly_cost), 2)
FROM shifts s JOIN users u ON u.user_id = s.user_id WHERE s.shift_date = :day""", "EUR, 2 decimals:dec2", "Work out the hours per shift first, then multiply by hourly_cost.", DAY)
q("on-time-client", 3, "Orders", "What percentage of the shipped orders of {client_name} left on or before ship_by?",
  """SELECT ROUND(100.0 * SUM(shipped_at <= ship_by) / COUNT(*), 1) FROM orders WHERE client_id = :client_id AND order_status = 'SHIPPED'""",
  "Percent, 1 decimal:dec1", "In SQLite a comparison is 1 or 0, so you can SUM it. CASE WHEN works everywhere.", CLIENT, 2)
q("busy-day", 3, "Orders", "On which date were the most orders created, and how many? On a tie, the earliest date.",
  "SELECT date(created_at) AS d, COUNT(*) AS n FROM orders GROUP BY d ORDER BY n DESC, d LIMIT 1", "Date:date|Orders:int", "Group by date(created_at).")
q("lead-hours", 3, "Orders", "How many hours are there on average between creating and shipping {priority} orders?",
  "SELECT ROUND(AVG((julianday(shipped_at) - julianday(created_at)) * 24), 1) FROM orders WHERE priority = :priority AND shipped_at IS NOT NULL",
  "Hours, 1 decimal:dec1", "AVG skips NULL, but a filter makes it clear.", "SELECT DISTINCT priority FROM orders WHERE shipped_at IS NOT NULL ORDER BY 1", 2)
q("overdue", 3, "Orders", """How many orders are open (NEW or PICKED) and already past ship_by when the data ends?
  Use the latest transaction_at as "now".""",
  """SELECT COUNT(*) FROM orders WHERE order_status IN ('NEW', 'PICKED') AND ship_by < (SELECT MAX(transaction_at) FROM transactions)""", "Orders:int",
  "Put the latest transaction_at in a subquery. Zero is a possible answer.")
q("lines-per-b2b", 3, "Orders", "How many order lines does a {type} order have on average?",
  """SELECT ROUND(1.0 * COUNT(*) / COUNT(DISTINCT o.order_id), 2) FROM order_lines l JOIN orders o ON o.order_id = l.order_id WHERE o.order_type = :type""",
  "Lines, 2 decimals:dec2", "Lines divided by distinct orders. Multiply by 1.0 first.", "SELECT DISTINCT order_type AS type FROM orders ORDER BY 1", 2)
q("big-orders", 3, "Orders", "How many orders have more than {n} order lines?",
  "SELECT COUNT(*) FROM (SELECT order_id FROM order_lines GROUP BY order_id HAVING COUNT(*) > :n)", "Orders:int", "GROUP BY with HAVING in a subquery, then count its rows.",
  "SELECT 5 AS n UNION SELECT 8 UNION SELECT 10", 1)
q("peak-hour", 3, "Transactions", "In which hour of the day (0 to 23) are the most PICK transactions finished? On a tie, the earliest hour.",
  """SELECT CAST(strftime('%H', transaction_at) AS INTEGER) AS h FROM transactions WHERE transaction_type = 'PICK' GROUP BY h ORDER BY COUNT(*) DESC, h LIMIT 1""",
  "Hour:int", "strftime('%H', transaction_at).")
q("count-accuracy", 3, "Transactions", "What percentage of COUNT transactions found exactly the expected quantity?",
  "SELECT ROUND(100.0 * SUM(counted_qty = expected_qty) / COUNT(*), 1) FROM transactions WHERE transaction_type = 'COUNT'", "Percent, 1 decimal:dec1",
  "Compare counted_qty with expected_qty.", maybe=True)
q("handling-time", 3, "Transactions", "How many seconds does a {type} transaction take on average?",
  "SELECT ROUND(AVG(duration_seconds), 1) FROM transactions WHERE transaction_type = :type", "Seconds, 1 decimal:dec1", "AVG(duration_seconds).",
  "SELECT DISTINCT transaction_type AS type FROM transactions WHERE duration_seconds IS NOT NULL AND transaction_type IN ('PICK','PUTAWAY','REPLENISH','RECEIVE') ORDER BY 1", 2)
q("dock-to-stock", 3, "Deliveries", "How many hours does it take on average from arrival until a delivery is completed?",
  "SELECT ROUND(AVG((julianday(completed_at) - julianday(arrived_at)) * 24), 1) FROM inbound WHERE inbound_status = 'COMPLETED'", "Hours, 1 decimal:dec1",
  "Only completed deliveries have completed_at.", maybe=True)
q("short-supplier", 3, "Deliveries", "Which supplier (supplier_id) delivered the most units too few, counting only short lines, and how many? On a tie, the lowest id.",
  """SELECT h.supplier_id, SUM(l.qty_expected - l.qty_received) AS missing FROM inbound_lines l JOIN inbound h ON h.inbound_id = l.inbound_id
WHERE l.qty_received < l.qty_expected GROUP BY h.supplier_id ORDER BY missing DESC, h.supplier_id LIMIT 1""", "supplier_id:int|Units:int", "Filter on qty_received < qty_expected before grouping.", maybe=True)
q("late-trips", 3, "Deliveries", "How many shipments left more than {n} minutes after their scheduled departure?",
  "SELECT COUNT(*) FROM shipments WHERE unixepoch(actual_departure) - unixepoch(scheduled_departure) > :n * 60".replace("unixepoch(", "strftime('%s', "), "Shipments:int",
  "strftime('%s', x) gives seconds, which avoids rounding trouble.", "SELECT 10 AS n UNION SELECT 15")
q("expiring", 3, "Stock", "How many units in stock expire within {n} days after the last day in the data? Count that last day as day 0.",
  "SELECT SUM(quantity) FROM inventory WHERE expiry_date <= date((SELECT MAX(transaction_at) FROM transactions), '+' || :n || ' days')", "Units:int",
  "date(x, '+30 days') adds days. Only lot-controlled stock has an expiry date.",
  "SELECT 30 AS n WHERE EXISTS (SELECT 1 FROM inventory WHERE expiry_date <= date((SELECT MAX(transaction_at) FROM transactions), '+30 days'))")
q("low-pick", 3, "Stock", """How many SKUs have a home location with stock in it that is at or below pick_min_qty?""",
  """SELECT COUNT(*) FROM (SELECT i.item_id FROM items i JOIN inventory n ON n.location_code = i.home_location
GROUP BY i.item_id, i.pick_min_qty HAVING SUM(n.quantity) <= i.pick_min_qty)""", "SKUs:int", "Join items to inventory on home_location, sum the lots, then use HAVING.")
q("zone-use", 3, "Locations", "What percentage of the unblocked RESERVE locations in zone {zone} holds stock?",
  """SELECT ROUND(100.0 * COUNT(n.location_code) / COUNT(*), 1) FROM locations l
LEFT JOIN (SELECT DISTINCT location_code FROM inventory) n ON n.location_code = l.location_code
WHERE l.location_type = 'RESERVE' AND l.is_blocked = 0 AND l.zone = :zone""", "Percent, 1 decimal:dec1", "LEFT JOIN the distinct codes from inventory. COUNT(column) skips NULL.",
  "SELECT DISTINCT zone FROM locations WHERE location_type = 'RESERVE' AND is_blocked = 0 ORDER BY 1", 2)
q("busiest-aisle", 3, "Locations", "From which aisle were the most PICK transactions made, and how many? On a tie, the lowest aisle number.",
  """SELECT l.aisle, COUNT(*) AS n FROM transactions t JOIN locations l ON l.location_code = t.from_location WHERE t.transaction_type = 'PICK'
GROUP BY l.aisle ORDER BY n DESC, l.aisle LIMIT 1""", "Aisle:int|Picks:int", "Join from_location to locations to get the aisle.")
q("month-sales", 3, "Money", "What were the units picked for {client_name} worth, at selling price, on orders shipped in {month_name}?",
  """SELECT ROUND(SUM(l.qty_picked * l.unit_price), 2) FROM order_lines l JOIN orders o ON o.order_id = l.order_id
WHERE o.client_id = :client_id AND strftime('%Y-%m', o.shipped_at) = :month""", "EUR, 2 decimals:dec2", "Filter on the month of shipped_at. unit_price is on the order line.",
  "SELECT c.client_id, c.client_name, m.month FROM clients c CROSS JOIN (" + MONTH + ") m WHERE c.client_id IN (SELECT client_id FROM items) ORDER BY 1, 3", 2)
q("margin", 3, "Items", "Which SKU has the largest difference between unit_price and unit_cost, and how much is it? On a tie, the first SKU.",
  "SELECT sku, ROUND(unit_price - unit_cost, 2) FROM items ORDER BY ROUND(unit_price - unit_cost, 2) DESC, sku LIMIT 1", "SKU:text|EUR, 2 decimals:dec2", "You can sort by a calculation.")
q("above-average", 3, "Items", "How many SKUs cost more than the average SKU of the same client?",
  "SELECT COUNT(*) FROM items i WHERE unit_cost > (SELECT AVG(unit_cost) FROM items x WHERE x.client_id = i.client_id)", "SKUs:int", "A correlated subquery, or join to the averages per client.")

# ================================================================ 4. hard: CTEs and window functions
q("picks-per-hour", 4, "People", """How many PICK transactions did {username} do per hour worked, over the whole dataset?
  Count hours from finished shifts only, breaks taken off. Count all their picks.""",
  """WITH hours AS (
  SELECT SUM((julianday(clock_out) - julianday(clock_in)) * 24 - break_minutes / 60.0) AS h
  FROM shifts WHERE user_id = :user_id AND clock_out IS NOT NULL
), picks AS (
  SELECT COUNT(*) AS n FROM transactions WHERE user_id = :user_id AND transaction_type = 'PICK'
)
SELECT ROUND(picks.n / hours.h, 1) FROM picks, hours""", "Picks per hour, 1 decimal:dec1", "Never join shifts straight to transactions: every pick would repeat the hours. Use two CTEs.", PICKER, 2)
q("fastest", 4, "People", """Which picker has the most PICK transactions per hour worked? Finished shifts only, breaks taken off, and only people with at least 4 finished shifts.""",
  """WITH hours AS (
  SELECT user_id, SUM((julianday(clock_out) - julianday(clock_in)) * 24 - break_minutes / 60.0) AS h
  FROM shifts WHERE clock_out IS NOT NULL GROUP BY user_id HAVING COUNT(*) >= 4
), picks AS (
  SELECT user_id, COUNT(*) AS n FROM transactions WHERE transaction_type = 'PICK' GROUP BY user_id
)
SELECT u.username, ROUND(p.n / h.h, 1) FROM picks p JOIN hours h ON h.user_id = p.user_id JOIN users u ON u.user_id = p.user_id
WHERE u.user_role = 'PICKER' ORDER BY p.n / h.h DESC LIMIT 1""", "Username:text|Picks per hour, 1 decimal:dec1", "One CTE for hours per user, one for picks per user, then join.")
q("longest-gap", 4, "People", "What was the longest time between two picks in a row of {username} on {day}?",
  """WITH p AS (
  SELECT strftime('%s', transaction_at) - strftime('%s', LAG(transaction_at) OVER (ORDER BY transaction_at, transaction_id)) AS gap
  FROM transactions WHERE user_id = :user_id AND transaction_type = 'PICK' AND date(transaction_at) = :day
)
SELECT ROUND(MAX(gap) / 60.0, 1) FROM p""", "Minutes, 1 decimal:dec1", "LAG(transaction_at) OVER (ORDER BY transaction_at) is the pick before.", PICKER_DAY, 2)
q("third-seller", 4, "Items", "Which SKU of {client_name} is number {n} by order lines? Break ties by SKU, alphabetically.",
  """WITH sales AS (
  SELECT i.sku, ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC, i.sku) AS place
  FROM order_lines l JOIN items i ON i.item_id = l.item_id WHERE i.client_id = :client_id GROUP BY i.sku
)
SELECT sku FROM sales WHERE place = :n""", "SKU:text", "ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC, sku) works together with GROUP BY.",
  "SELECT client_id, client_name, n FROM (" + CLIENT + ") CROSS JOIN (SELECT 3 AS n UNION SELECT 5) ORDER BY 1, 3", 2)
q("top-ten-share", 4, "Items", "What percentage of all order lines is for the {n} SKUs with the most order lines?",
  """WITH sales AS (
  SELECT item_id, COUNT(*) AS n, ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC, item_id) AS place FROM order_lines GROUP BY item_id
)
SELECT ROUND(100.0 * SUM(CASE WHEN place <= :n THEN n END) / SUM(n), 1) FROM sales""", "Percent, 1 decimal:dec1", "Rank the SKUs in a CTE, then use SUM with CASE.", "SELECT 10 AS n UNION SELECT 20 UNION SELECT 50", 2)
q("pairs", 4, "Items", """Which two SKUs of {client_name} are on the same order most often, and on how many orders? Give the alphabetically first SKU of the pair first.
  On a tie, take the first pair alphabetically.""",
  """SELECT ia.sku, ib.sku, COUNT(*) AS n
FROM order_lines a JOIN order_lines b ON b.order_id = a.order_id
JOIN items ia ON ia.item_id = a.item_id JOIN items ib ON ib.item_id = b.item_id
WHERE ia.client_id = :client_id AND ia.sku < ib.sku
GROUP BY ia.sku, ib.sku ORDER BY n DESC, ia.sku, ib.sku LIMIT 1""", "First SKU:text|Second SKU:text|Orders:int", "Join order_lines to itself on order_id, and keep only pairs where the first SKU < the second.", CLIENT, maybe=True)
q("biggest-jump", 4, "Orders", """Sort the days with shipped orders by date. On which date did the number of shipped orders rise the most compared with the day before in that list, and by how many?
  On a tie, the earliest.""",
  """WITH days AS (
  SELECT date(shipped_at) AS d, COUNT(*) AS n FROM orders WHERE shipped_at IS NOT NULL GROUP BY d
), changes AS (
  SELECT d, n - LAG(n) OVER (ORDER BY d) AS change FROM days
)
SELECT d, change FROM changes ORDER BY change DESC, d LIMIT 1""", "Date:date|More orders:int", "Count per day in a CTE, then LAG(n) OVER (ORDER BY day).", maybe=True)
q("milestone", 4, "Orders", "On which date did the running total of shipped orders reach {n}?",
  """WITH days AS (
  SELECT date(shipped_at) AS d, COUNT(*) AS n FROM orders WHERE shipped_at IS NOT NULL GROUP BY d
), running AS (
  SELECT d, SUM(n) OVER (ORDER BY d) AS total FROM days
)
SELECT MIN(d) FROM running WHERE total >= :n""", "Date:date", "SUM(n) OVER (ORDER BY day) is a running total.",
  "SELECT CAST(COUNT(*) * f / 100 AS INTEGER) / 10 * 10 + 10 AS n FROM orders CROSS JOIN (SELECT 30 AS f UNION SELECT 50 UNION SELECT 70) WHERE order_status = 'SHIPPED' GROUP BY f", 2, maybe=True)
q("median-lines", 4, "Orders", "What is the median number of minutes between pick_started_at and picked_at, for orders with at least 5 order lines?",
  """WITH t AS (
  SELECT (julianday(o.picked_at) - julianday(o.pick_started_at)) * 1440 AS minutes
  FROM orders o JOIN order_lines l ON l.order_id = o.order_id WHERE o.picked_at IS NOT NULL
  GROUP BY o.order_id HAVING COUNT(*) >= 5
), ranked AS (
  SELECT minutes, ROW_NUMBER() OVER (ORDER BY minutes) AS place, COUNT(*) OVER () AS n FROM t
)
SELECT ROUND(AVG(minutes), 1) FROM ranked WHERE place IN ((n + 1) / 2, (n + 2) / 2)""", "Minutes, 1 decimal:dec1",
  "SQLite has no MEDIAN. Number the rows, then average the middle one or two.")
q("repeat-buyers", 4, "Orders", "Of all B2C customers with at least one order, what percentage ordered more than once?",
  """WITH buyers AS (
  SELECT customer_id, COUNT(*) AS n FROM orders WHERE order_type = 'B2C' GROUP BY customer_id
)
SELECT ROUND(100.0 * SUM(n > 1) / COUNT(*), 1) FROM buyers""", "Percent, 1 decimal:dec1", "Count orders per customer in a CTE first.")
q("not-picked-in-time", 4, "Orders", "Of the orders that shipped after ship_by, what percentage had also not been fully picked by ship_by?",
  "SELECT ROUND(100.0 * SUM(picked_at > ship_by) / COUNT(*), 1) FROM orders WHERE shipped_at > ship_by", "Percent, 1 decimal:dec1",
  "First narrow down to late orders. Then compare picked_at with ship_by.", maybe=True)
q("storage-bill", 4, "Money", "What does {client_name} pay for storage in {month_name}? Each row in daily_stock is one day: locations_used times storage_rate.",
  """SELECT ROUND(SUM(d.locations_used) * c.storage_rate, 2) FROM daily_stock d JOIN clients c ON c.client_id = d.client_id
WHERE d.client_id = :client_id AND strftime('%Y-%m', d.snapshot_date) = :month GROUP BY c.client_id""", "EUR, 2 decimals:dec2", "Sum the locations over the days, then multiply. Round once, at the end.",
  "SELECT c.client_id, c.client_name, m.month FROM clients c CROSS JOIN (" + MONTH + ") m WHERE c.client_id IN (SELECT client_id FROM items) ORDER BY 1, 3", 2)
q("shrinkage", 4, "Money", """What is the net effect of all ADJUST transactions with reason COUNT_DIFFERENCE on the stock value, at cost?
  Units that were found count as plus, units that were missing as minus.""",
  """SELECT ROUND(SUM(CASE WHEN t.to_location IS NOT NULL THEN t.quantity ELSE -t.quantity END * i.unit_cost), 2)
FROM transactions t JOIN items i ON i.item_id = t.item_id WHERE t.transaction_type = 'ADJUST' AND t.reason_code = 'COUNT_DIFFERENCE'""",
  "EUR, 2 decimals:dec2", "Found units have a to_location, missing units a from_location. The answer can be negative.", maybe=True)
q("cover", 4, "Stock", "How many days does the stock of SKU {sku} last? Divide the units in stock by the average units per day on SHIP transactions in the last {n} days before the latest transaction_at.",
  """WITH latest AS (SELECT MAX(transaction_at) AS t FROM transactions), used AS (
  SELECT SUM(quantity) / CAST(:n AS REAL) AS per_day FROM transactions, latest
  WHERE item_id = :item_id AND transaction_type = 'SHIP' AND transaction_at > datetime(latest.t, '-' || :n || ' days')
), stock AS (SELECT SUM(quantity) AS units FROM inventory WHERE item_id = :item_id)
SELECT ROUND(units / per_day, 1) FROM stock, used""", "Days, 1 decimal:dec1", "Three small CTEs: the latest moment, usage per day, and stock. datetime(x, '-14 days') goes back in time.",
  """SELECT i.item_id, i.sku, 14 AS n FROM orders o JOIN order_lines l ON l.order_id = o.order_id JOIN items i ON i.item_id = l.item_id
     WHERE l.qty_picked > 0 AND o.shipped_at > (SELECT datetime(MAX(transaction_at), '-13 days') FROM transactions)
     AND i.item_id IN (SELECT item_id FROM inventory) GROUP BY 1, 2 HAVING COUNT(*) >= 5 ORDER BY 1""", 2)
q("oldest-lot", 4, "Stock", "Which SKU has the most different lots in stock, and how many? On a tie, the first SKU alphabetically.",
  """SELECT i.sku, COUNT(DISTINCT n.lot_number) AS lots FROM inventory n JOIN items i ON i.item_id = n.item_id WHERE n.lot_number IS NOT NULL
GROUP BY i.sku ORDER BY lots DESC, i.sku LIMIT 1""", "SKU:text|Lots:int", "Only lot-controlled items have a lot number.", maybe=True)
q("slow-supplier", 4, "Deliveries", """Which supplier (supplier_id) has the highest share of deliveries arriving after expected_date? Only suppliers with at least {n} arrived deliveries.
  On a tie, the lowest id.""",
  """WITH s AS (
  SELECT supplier_id, 100.0 * SUM(date(arrived_at) > expected_date) / COUNT(*) AS late FROM inbound
  WHERE arrived_at IS NOT NULL GROUP BY supplier_id HAVING COUNT(*) >= :n
)
SELECT supplier_id, ROUND(late, 1) FROM s ORDER BY late DESC, supplier_id LIMIT 1""", "supplier_id:int|Percent late, 1 decimal:dec1", "HAVING sets the minimum, then sort by the share.",
  "SELECT 5 AS n WHERE EXISTS (SELECT 1 FROM inbound WHERE arrived_at IS NOT NULL GROUP BY supplier_id HAVING COUNT(*) >= 5)")
q("wrong-abc", 4, "Locations", "Of the {n} SKUs with the most PICK transactions (ties by item_id), how many have a home location farther from the dock (y_m) than the average racking location?",
  """WITH top AS (
  SELECT item_id FROM transactions WHERE transaction_type = 'PICK' GROUP BY item_id ORDER BY COUNT(*) DESC, item_id LIMIT :n
)
SELECT COUNT(*) FROM top JOIN items i ON i.item_id = top.item_id JOIN locations l ON l.location_code = i.home_location
WHERE l.y_m > (SELECT AVG(y_m) FROM locations WHERE aisle IS NOT NULL)""", "SKUs:int", "Get the top SKUs in a CTE with LIMIT. The average goes in a subquery over locations with an aisle.", "SELECT 50 AS n UNION SELECT 100")

# ================================================================ 5. expert: several steps
q("stock-then", 5, "Stock", """How many units of SKU {sku} were in the building at the end of {day}? Work it out from the transactions:
  units enter at to_location and leave at from_location.""",
  """WITH moves AS (
  SELECT quantity AS units FROM transactions WHERE item_id = :item_id AND to_location IS NOT NULL AND transaction_at < date(:day, '+1 day')
  UNION ALL
  SELECT -quantity FROM transactions WHERE item_id = :item_id AND from_location IS NOT NULL AND transaction_at < date(:day, '+1 day')
)
SELECT SUM(units) FROM moves""", "Units:int", "UNION ALL the plus side and the minus side, then sum. Moves inside the building cancel out.",
  f"SELECT i.item_id, i.sku, d.day FROM ({SOLD_ITEM}) i CROSS JOIN (SELECT day FROM ({DAY}) ORDER BY day LIMIT 1 OFFSET (SELECT COUNT(*) / 2 FROM ({DAY}))) d", 2)
q("location-then", 5, "Stock", "How many units were in location {code} at the end of {day}, according to the transactions?",
  """SELECT COALESCE(SUM(CASE WHEN to_location = :code THEN quantity ELSE 0 END - CASE WHEN from_location = :code THEN quantity ELSE 0 END), 0)
FROM transactions WHERE (to_location = :code OR from_location = :code) AND transaction_at < date(:day, '+1 day')""", "Units:int",
  "Plus when to_location is this one, minus when from_location is. A COUNT has both and moves nothing.",
  f"""SELECT i.home_location AS code, d.day FROM ({SOLD_ITEM}) s JOIN items i ON i.item_id = s.item_id
      CROSS JOIN (SELECT day FROM ({DAY}) ORDER BY day LIMIT 1 OFFSET (SELECT COUNT(*) / 3 FROM ({DAY}))) d ORDER BY 1""", 2)
q("trace-lot", 5, "Stock", "Lot {lot} is recalled. To how many different customers was it shipped, how many units did they get, and how many units are still in stock?",
  """WITH sent AS (
  SELECT COUNT(DISTINCT o.customer_id) AS customers, COALESCE(SUM(t.quantity), 0) AS units
  FROM transactions t JOIN orders o ON o.order_id = t.order_id WHERE t.lot_number = :lot AND t.transaction_type = 'SHIP'
), here AS (
  SELECT COALESCE(SUM(quantity), 0) AS units FROM inventory WHERE lot_number = :lot
)
SELECT sent.customers, sent.units, here.units FROM sent, here""", "Customers:int|Units shipped:int|Units in stock:int", "Follow SHIP transactions to orders for the customers, and look in inventory for the rest.",
  """SELECT lot_number AS lot FROM transactions WHERE transaction_type = 'SHIP' AND lot_number IS NOT NULL GROUP BY 1 HAVING COUNT(DISTINCT order_id) >= 3 ORDER BY 1""", 2)
q("abc", 5, "Items", """Do an ABC analysis on order lines. Sort SKUs by order lines (most first, ties by item_id). A SKU is in class A when the SKUs before it together have less than 80% of all order lines,
  in class B when that is less than 95%, and otherwise in class C. How many SKUs that were ordered are in each class?""",
  """WITH sales AS (
  SELECT item_id, COUNT(*) AS n FROM order_lines GROUP BY item_id
), running AS (
  SELECT 1.0 * (SUM(n) OVER (ORDER BY n DESC, item_id ROWS UNBOUNDED PRECEDING) - n) / SUM(n) OVER () AS before FROM sales
)
SELECT SUM(before < 0.80), SUM(before >= 0.80 AND before < 0.95), SUM(before >= 0.95) FROM running""", "A:int|B:int|C:int",
  "Running total minus the row itself, divided by the grand total.")
q("streak", 5, "People", "What is the longest run of calendar days in a row on which {username} worked?",
  """WITH days AS (
  SELECT DISTINCT shift_date AS d FROM shifts WHERE user_id = :user_id
), islands AS (
  SELECT julianday(d) - ROW_NUMBER() OVER (ORDER BY d) AS island FROM days
), runs AS (
  SELECT COUNT(*) AS n FROM islands GROUP BY island
)
SELECT MAX(n) FROM runs""", "Days:int", "Gaps and islands: date minus row number stays the same within an unbroken run.",
  PICKER.replace("u.user_role = 'PICKER'", "u.contract_type = 'FULL_TIME'"), 2)
q("distance", 5, "People", """How many metres did {username} walk between picks on {day}? Take the distance between two picks in a row as
  |x difference| + |y difference| of from_location, and round the total to whole metres.""",
  """WITH stops AS (
  SELECT l.x_m, l.y_m, LAG(l.x_m) OVER w AS px, LAG(l.y_m) OVER w AS py
  FROM transactions t JOIN locations l ON l.location_code = t.from_location
  WHERE t.user_id = :user_id AND t.transaction_type = 'PICK' AND date(t.transaction_at) = :day
  WINDOW w AS (ORDER BY t.transaction_at, t.transaction_id)
)
SELECT CAST(ROUND(SUM(ABS(x_m - px) + ABS(y_m - py))) AS INTEGER) FROM stops""", "Metres:int", "x_m and y_m are on locations. LAG both of them, ordered by transaction_at and transaction_id.", PICKER_DAY, 2)
q("at-once", 5, "Orders", """What was the highest number of orders being picked at the same moment on {day}? An order counts from pick_started_at until picked_at.
  Skip orders where both are the same. When one order ends in the same second another starts, count the end first.""",
  """WITH events AS (
  SELECT pick_started_at AS t, 1 AS change FROM orders WHERE date(pick_started_at) = :day AND picked_at > pick_started_at
  UNION ALL
  SELECT picked_at, -1 FROM orders WHERE date(pick_started_at) = :day AND picked_at > pick_started_at
), running AS (
  SELECT SUM(change) OVER (ORDER BY t, change ROWS UNBOUNDED PRECEDING) AS busy FROM events
)
SELECT MAX(busy) FROM running""", "Orders:int", "Make one row of +1 per start and one of -1 per end, and take a running total ordered by time.", SHIP_DAY, 2)
q("came-back", 5, "Orders", """Take the B2C customers whose first order was in the first {n} days of the data (counted from the first order date, which is day 1).
  What percentage of them ordered again within 14 days after that first order?""",
  """WITH b AS (
  SELECT customer_id, created_at, MIN(created_at) OVER (PARTITION BY customer_id) AS first_at FROM orders WHERE order_type = 'B2C'
), start AS (SELECT date(MIN(created_at)) AS d FROM orders), cohort AS (
  SELECT customer_id, MAX(created_at > first_at AND created_at <= datetime(first_at, '+14 days')) AS again
  FROM b, start WHERE date(first_at) < date(start.d, '+' || :n || ' days') GROUP BY customer_id
)
SELECT ROUND(100.0 * SUM(again) / COUNT(*), 1) FROM cohort""", "Percent, 1 decimal:dec1", "MIN(created_at) OVER (PARTITION BY customer_id) puts the first order next to every order.",
  "SELECT 7 AS n WHERE (SELECT julianday(MAX(created_at)) - julianday(MIN(created_at)) FROM orders) >= 21", maybe=True)
q("full-invoice", 5, "Money", """Make the full invoice for {client_name} for {month_name}: storage (daily_stock.locations_used times storage_rate), plus inbound_rate for every RECEIVE transaction,
  plus pick_rate for every different order line with a PICK transaction in that month. What is the total?""",
  """WITH storage AS (
  SELECT COALESCE(SUM(locations_used), 0) AS n FROM daily_stock WHERE client_id = :client_id AND strftime('%Y-%m', snapshot_date) = :month
), received AS (
  SELECT COUNT(*) AS n FROM transactions WHERE client_id = :client_id AND transaction_type = 'RECEIVE' AND strftime('%Y-%m', transaction_at) = :month
), picked AS (
  SELECT COUNT(DISTINCT order_line_id) AS n FROM transactions WHERE client_id = :client_id AND transaction_type = 'PICK' AND strftime('%Y-%m', transaction_at) = :month
)
SELECT ROUND(storage.n * c.storage_rate + received.n * c.inbound_rate + picked.n * c.pick_rate, 2)
FROM clients c, storage, received, picked WHERE c.client_id = :client_id""", "EUR, 2 decimals:dec2", "One CTE per part of the invoice, each giving one number. Then multiply and add.",
  "SELECT c.client_id, c.client_name, m.month FROM clients c CROSS JOIN (" + MONTH + ") m WHERE c.client_id IN (SELECT client_id FROM items) ORDER BY 1, 3", 2)
q("best-per-client", 5, "Money", """For every client, take the SKU with the highest sales value (qty_picked times unit_price over all order lines). Which client's best SKU has the lowest value, and what is that SKU?
  Break ties by SKU, alphabetically.""",
  """WITH sales AS (
  SELECT i.client_id, i.sku, SUM(l.qty_picked * l.unit_price) AS value FROM order_lines l JOIN items i ON i.item_id = l.item_id GROUP BY i.client_id, i.sku
), best AS (
  SELECT client_id, sku, value, ROW_NUMBER() OVER (PARTITION BY client_id ORDER BY value DESC, sku) AS place FROM sales
)
SELECT c.client_name, b.sku FROM best b JOIN clients c ON c.client_id = b.client_id WHERE b.place = 1 ORDER BY b.value, b.sku LIMIT 1""",
  "Client:text|SKU:text", "ROW_NUMBER() OVER (PARTITION BY client_id ORDER BY value DESC) finds the best per client.")
q("replenished-most", 5, "Transactions", """Look at the PICK transactions from each SKU's home location and the REPLENISH transactions into it. Of the SKUs with at least {n} such picks,
  which has the most replenishments per 100 picks? On a tie, the first SKU alphabetically.""",
  """WITH picks AS (
  SELECT i.item_id, COUNT(*) AS n FROM items i JOIN transactions t ON t.from_location = i.home_location AND t.item_id = i.item_id
  WHERE t.transaction_type = 'PICK' GROUP BY i.item_id HAVING COUNT(*) >= :n
), refills AS (
  SELECT i.item_id, COUNT(*) AS n FROM items i JOIN transactions t ON t.to_location = i.home_location AND t.item_id = i.item_id
  WHERE t.transaction_type = 'REPLENISH' GROUP BY i.item_id
)
SELECT i.sku, ROUND(100.0 * r.n / p.n, 1) FROM picks p JOIN refills r ON r.item_id = p.item_id JOIN items i ON i.item_id = p.item_id
ORDER BY 1.0 * r.n / p.n DESC, i.sku LIMIT 1""", "SKU:text|Per 100 picks, 1 decimal:dec1", "Count picks and refills in separate CTEs, then join them.", "SELECT 30 AS n", maybe=True)
q("after-truck", 5, "Deliveries", """For every completed delivery, take the time from arrived_at until its first PUTAWAY transaction (linked by inbound_id).
  What is the average in minutes, and how many deliveries waited longer than {n} minutes?""",
  """WITH first AS (
  SELECT h.inbound_id, (strftime('%s', MIN(t.transaction_at)) - strftime('%s', h.arrived_at)) / 60.0 AS minutes
  FROM inbound h JOIN transactions t ON t.inbound_id = h.inbound_id AND t.transaction_type = 'PUTAWAY'
  WHERE h.inbound_status = 'COMPLETED' GROUP BY h.inbound_id
)
SELECT ROUND(AVG(minutes), 1), SUM(minutes > :n) FROM first""", "Average minutes, 1 decimal:dec1|Deliveries:int", "MIN(transaction_at) per delivery in a CTE, then aggregate once more.", "SELECT 15 AS n UNION SELECT 30", maybe=True)
q("aisle-share-day", 5, "Locations", """For each day, find the aisle with the most PICK transactions (ties: lowest aisle). Which aisle was the busiest on the most days, and on how many?
  On a tie, the lowest aisle.""",
  """WITH per_day AS (
  SELECT date(t.transaction_at) AS d, l.aisle, COUNT(*) AS n FROM transactions t JOIN locations l ON l.location_code = t.from_location
  WHERE t.transaction_type = 'PICK' GROUP BY d, l.aisle
), winners AS (
  SELECT aisle, ROW_NUMBER() OVER (PARTITION BY d ORDER BY n DESC, aisle) AS place FROM per_day
)
SELECT aisle, COUNT(*) AS days FROM winners WHERE place = 1 GROUP BY aisle ORDER BY days DESC, aisle LIMIT 1""", "Aisle:int|Days:int",
  "Three steps: picks per day and aisle, the winner per day, then count the wins.")


# ---------------------------------------------------------------- filling them in
def fill_sql(sql, values):
    """Put values where :names are, so the shown solution runs as it is."""
    def literal(match):
        value = values[match.group(1)]
        return str(value) if isinstance(value, (int, float)) else "'" + str(value).replace("'", "''") + "'"
    return re.sub(":(" + "|".join(map(re.escape, sorted(values, key=len, reverse=True))) + r")\b", literal, sql) if values else sql


def make(con, seed, messy=False):
    """All questions for a dataset, without answers. `con` is an open sqlite3 connection."""
    top = con.execute("SELECT COALESCE(MAX(order_id), 1) FROM orders").fetchone()[0]
    groups, candidates = {level: [] for level in range(1, 6)}, {}
    for t in TEMPLATES:
        if t["clean"] and messy:
            continue
        rng, rows = random.Random(f"{seed}-{t['key']}"), [{}]
        if t["pick"]:
            if ":start" in t["pick"]:
                rows = []
                for _ in range(t["times"]):                      # look in several places, not only at one stretch of orders
                    rows += query(con, fill_sql(t["pick"], {"start": rng.randint(1, max(1, int(top * .85)))}))
                rows = rows or query(con, fill_sql(t["pick"], {"start": 0}))
            else:
                if t["pick"] not in candidates:
                    candidates[t["pick"]] = query(con, t["pick"])
                rows = candidates[t["pick"]]
            rows = [dict(r) for r in {tuple(r.items()): None for r in rows}]
            rows = rng.sample(rows, min(t["times"], len(rows)))
        if t["maybe"]:
            rows = [v for v in rows if None not in (con.execute(fill_sql(t["answer"], v)).fetchone() or (None,))]
        for n, values in enumerate(rows):
            words = dict(values)
            if "month" in values:
                year, month = values["month"].split("-")
                words["month_name"] = f"{calendar.month_name[int(month)]} {year}"
            groups[t["level"]].append((n, {"id": f"{t['key']}-{n + 1}", "level": t["level"], "topic": t["topic"], "fields": t["fields"],
                                           "ask": t["ask"].format(**words), "hint": t["hint"], "sql": fill_sql(t["answer"], values)}))
    result = []
    for level in range(1, 6):                                    # second versions come later, so the same kind isn't asked twice in a row
        result += [question for _, question in sorted(groups[level], key=lambda g: g[0])]
    for number, question in enumerate(result, 1):
        question["number"] = number
    return result


def query(con, sql):
    cursor = con.execute(sql)
    names = [c[0] for c in cursor.description]
    return [dict(zip(names, row)) for row in cursor]


def right(kind, given, answer):
    """Is this answer right? Forgiving about spaces, capitals, thousands separators, units and the last decimal."""
    given = " ".join(str(given).split())
    if kind == "text":
        return given.casefold() == " ".join(str(answer).split()).casefold()
    if kind == "date":
        return given == str(answer)
    if kind == "time":
        match = re.fullmatch(r"(\d{1,2}):(\d{2})(:\d{2})?", given)
        return bool(match) and f"{int(match[1]):02d}:{match[2]}" == answer
    if kind == "int" and re.fullmatch(r"\d{1,3}(\.\d{3})+", given):
        given = given.replace(".", "")                           # 1.234 is how much of Europe writes 1,234
    number = read_number(given)
    if number is None:
        return False
    decimals = int(kind[3:]) if kind.startswith("dec") else 0
    slack = 10 ** -decimals * 1.01 if decimals else 1e-9         # one step in the last decimal, for people who round differently
    return abs(number - float(answer)) <= slack


def read_number(text):
    """1234.5, 1,234.5, 1.234,5, 1 234,5, € 12.50 and 97% are all numbers. None if it isn't one."""
    text = re.sub(r"(?i)[\s€%'\u00a0]|eur", "", text)
    if re.fullmatch(r"[-+]?\d{1,3}(,\d{3})+(\.\d+)?", text):
        text = text.replace(",", "")
    elif re.fullmatch(r"[-+]?\d{1,3}(\.\d{3})+,\d+", text):
        text = text.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"[-+]?\d+,\d+", text):
        text = text.replace(",", ".")
    return float(text) if re.fullmatch(r"[-+]?(\d+\.?\d*|\.\d+)", text) else None
