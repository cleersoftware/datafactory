"""Every table and column in a dataset, in one place.

The SQLite file, the SQL dumps, the data dictionary and the SQL editor's side panel
are all made from TABLES. Add a column here and it shows up everywhere.
"""

# Types are plain SQL that SQLite, PostgreSQL and MySQL all accept.
# "BOOL" is stored as 0/1 so the same data loads into every database.
PK, REQ = "PRIMARY KEY", "NOT NULL"


class Column:
    def __init__(self, name, type_, about, flags="", ref=None):
        self.name, self.type, self.about, self.flags, self.ref = name, type_, about, flags, ref

    @property
    def sql_type(self):
        return "SMALLINT" if self.type == "BOOL" else self.type


class Table:
    def __init__(self, name, about, columns, indexes=()):
        self.name, self.about, self.indexes = name, about, indexes
        self.columns = [Column(*c) if len(c) == 3 else Column(c[0], c[1], c[2], *c[3:]) for c in columns]

    @property
    def names(self):
        return [c.name for c in self.columns]

    @property
    def key(self):
        return next(c.name for c in self.columns if PK in c.flags)

    def insert_sql(self):
        return f"INSERT INTO {self.name} ({', '.join(self.names)}) VALUES ({', '.join('?' * len(self.columns))})"


TABLES = [
    Table("dataset_info", "How this dataset was made: name, seed, settings and row counts.", [
        ("info_key", "VARCHAR(60)", "Name of the setting", PK),
        ("info_value", "TEXT", "Its value"),
    ]),
    Table("clients", "Companies whose goods are stored here (this is a third-party warehouse).", [
        ("client_id", "INTEGER", "Client number", PK),
        ("client_code", "VARCHAR(10)", "Short code, also the start of every SKU", "NOT NULL UNIQUE"),
        ("client_name", "VARCHAR(100)", "Company name", REQ),
        ("industry", "VARCHAR(60)", "What they sell"),
        ("city", "VARCHAR(60)", "Head office city"),
        ("country", "CHAR(2)", "Head office country (ISO code)"),
        ("contact_email", "VARCHAR(120)", "Contact address (example.com, never real)"),
        ("contract_start", "DATE", "First day of the contract"),
        ("storage_rate", "DECIMAL(8,3)", "EUR per occupied location per day"),
        ("inbound_rate", "DECIMAL(8,2)", "EUR per pallet or carton stack received"),
        ("pick_rate", "DECIMAL(8,2)", "EUR per order line picked"),
        ("sla_target_pct", "DECIMAL(5,2)", "Promised share of orders shipped on time"),
        ("is_active", "BOOL", "1 while the contract runs", REQ),
    ]),
    Table("suppliers", "Vendors that send goods to the warehouse on behalf of a client.", [
        ("supplier_id", "INTEGER", "Supplier number", PK),
        ("client_id", "INTEGER", "Client this supplier delivers for", REQ, "clients.client_id"),
        ("supplier_name", "VARCHAR(100)", "Company name", REQ),
        ("country", "CHAR(2)", "Ships from (ISO code)"),
        ("lead_time_days", "INTEGER", "Agreed days from order to delivery"),
    ]),
    Table("items", "Item master: one row per SKU.", [
        ("item_id", "INTEGER", "Item number", PK),
        ("sku", "VARCHAR(30)", "Stock keeping unit code", "NOT NULL UNIQUE"),
        ("sku_name", "VARCHAR(120)", "Short product name", REQ),
        ("sku_description", "VARCHAR(255)", "Longer description"),
        ("client_id", "INTEGER", "Owner of the goods", REQ, "clients.client_id"),
        ("supplier_id", "INTEGER", "Usual supplier", "", "suppliers.supplier_id"),
        ("category", "VARCHAR(40)", "Product category", REQ),
        ("abc_class", "CHAR(1)", "A = fast mover, B = medium, C = slow. Set at the last review, so not always still true"),
        ("barcode", "VARCHAR(13)", "EAN-13 in the in-store range (starts with 2), with a valid check digit"),
        ("length_cm", "DECIMAL(8,1)", "One unit, longest side"),
        ("width_cm", "DECIMAL(8,1)", "One unit, width"),
        ("height_cm", "DECIMAL(8,1)", "One unit, height"),
        ("weight_kg", "DECIMAL(9,3)", "One unit, gross weight"),
        ("units_per_case", "INTEGER", "Units in one case"),
        ("units_per_pallet", "INTEGER", "Units on a full pallet"),
        ("storage_class", "VARCHAR(10)", "Zone it must be kept in: SHELVING, PALLET, CHILLED or HAZMAT", REQ),
        ("is_fragile", "BOOL", "1 = handle with care", REQ),
        ("is_hazmat", "BOOL", "1 = dangerous goods", REQ),
        ("hazard_class", "VARCHAR(60)", "Dangerous goods class, empty for normal goods"),
        ("is_lot_controlled", "BOOL", "1 = tracked by lot and expiry date", REQ),
        ("shelf_life_days", "INTEGER", "Days from production to expiry, for lot-controlled items"),
        ("unit_cost", "DECIMAL(10,2)", "Purchase cost in EUR"),
        ("unit_price", "DECIMAL(10,2)", "Selling price in EUR"),
        ("home_location", "VARCHAR(20)", "Fixed pick location", "", "locations.location_code"),
        ("pick_min_qty", "INTEGER", "Replenish the pick location at or below this quantity"),
        ("pick_max_qty", "INTEGER", "Units that fit in the pick location"),
        ("reorder_point", "INTEGER", "Order more when stock plus open orders drops to this"),
        ("reorder_qty", "INTEGER", "Usual purchase quantity"),
        ("item_status", "VARCHAR(15)", "ACTIVE or DISCONTINUED", REQ),
        ("created_on", "DATE", "Day the SKU was set up"),
    ], ["client_id", "category"]),
    Table("aisles", "One row per aisle: how the racking is set up.", [
        ("aisle", "INTEGER", "Aisle number", PK),
        ("zone", "VARCHAR(10)", "SHELVING, PALLET, CHILLED or HAZMAT", REQ),
        ("rack_type", "VARCHAR(40)", "Kind of racking"),
        ("first_bin", "INTEGER", "First bin number. Aisles that start later leave open floor before it", REQ),
        ("last_bin", "INTEGER", "Last bin number", REQ),
        ("levels", "INTEGER", "Levels, counted from the floor", REQ),
        ("is_open", "BOOL", "0 = closed, nothing is stored there", REQ),
        ("x_m", "DECIMAL(8,2)", "Centre of the aisle on the floor plan, metres from the left wall"),
        ("length_m", "DECIMAL(8,2)", "Length of the racking in metres"),
    ]),
    Table("locations", "Every place stock can be. Racking codes read aisle-level-bin, like 001-02-0045.", [
        ("location_id", "INTEGER", "Location number", PK),
        ("location_code", "VARCHAR(20)", "The label on the rack", "NOT NULL UNIQUE"),
        ("location_type", "VARCHAR(10)", "PICK, RESERVE, DOCK, STAGING or RETURNS", REQ),
        ("zone", "VARCHAR(10)", "Storage zone, or FLOOR for docks and staging", REQ),
        ("aisle", "INTEGER", "Aisle number, empty on the floor", "", "aisles.aisle"),
        ("rack_level", "INTEGER", "Level, 1 is the floor level"),
        ("bin", "INTEGER", "Bin number. Odd bins are on the left, even bins on the right"),
        ("width_cm", "INTEGER", "Inside width"),
        ("depth_cm", "INTEGER", "Inside depth"),
        ("height_cm", "INTEGER", "Inside height"),
        ("max_weight_kg", "INTEGER", "Weight limit"),
        ("is_blocked", "BOOL", "1 = may not be used", REQ),
        ("block_reason", "VARCHAR(30)", "Why it is blocked"),
        ("x_m", "DECIMAL(8,2)", "Floor plan position, metres from the left wall"),
        ("y_m", "DECIMAL(8,2)", "Floor plan position, metres from the dock side"),
        ("z_m", "DECIMAL(8,2)", "Height of the shelf above the floor in metres"),
        ("pick_sequence", "INTEGER", "Walking order for pickers: up one aisle, down the next"),
    ], ["aisle"]),
    Table("users", "People who work in the warehouse system.", [
        ("user_id", "INTEGER", "User number", PK),
        ("username", "VARCHAR(40)", "Login name", "NOT NULL UNIQUE"),
        ("first_name", "VARCHAR(40)", "First name (made up)"),
        ("last_name", "VARCHAR(40)", "Last name (made up)"),
        ("email", "VARCHAR(120)", "Address (example.com, never real)"),
        ("user_role", "VARCHAR(25)", "PICKER, REACH_DRIVER, RECEIVER, LOADER, INVENTORY, SUPERVISOR, an office role or SYSTEM", REQ),
        ("shift_name", "VARCHAR(10)", "EARLY (06:00-14:00) or LATE (14:00-22:00)"),
        ("contract_type", "VARCHAR(10)", "FULL_TIME or PART_TIME (three days a week)"),
        ("equipment", "VARCHAR(30)", "What they usually work with"),
        ("hourly_cost", "DECIMAL(8,2)", "Employer cost per hour in EUR"),
        ("hired_on", "DATE", "First working day"),
        ("left_on", "DATE", "Last working day, empty if still employed"),
        ("is_active", "BOOL", "1 = can log in", REQ),
    ]),
    Table("shifts", "Clocked hours: one row per person per day worked.", [
        ("shift_id", "INTEGER", "Shift number", PK),
        ("user_id", "INTEGER", "Who worked", REQ, "users.user_id"),
        ("shift_date", "DATE", "Working day", REQ),
        ("clock_in", "TIMESTAMP", "Start", REQ),
        ("clock_out", "TIMESTAMP", "End, empty if still at work"),
        ("break_minutes", "INTEGER", "Unpaid break"),
    ], ["user_id", "shift_date"]),
    Table("carriers", "Transport companies that collect outbound orders.", [
        ("carrier_id", "INTEGER", "Carrier number", PK),
        ("carrier_name", "VARCHAR(60)", "Company name", REQ),
        ("service_level", "VARCHAR(20)", "PARCEL, EXPRESS or FREIGHT", REQ),
        ("cost_per_order", "DECIMAL(8,2)", "Base cost in EUR"),
        ("cost_per_kg", "DECIMAL(8,3)", "Extra cost per kg in EUR"),
    ]),
    Table("customers", "Who the clients' orders are sent to.", [
        ("customer_id", "INTEGER", "Customer number", PK),
        ("client_id", "INTEGER", "Client they buy from", REQ, "clients.client_id"),
        ("customer_name", "VARCHAR(100)", "Person or shop (made up)", REQ),
        ("customer_type", "VARCHAR(5)", "B2C (consumer) or B2B (shop)", REQ),
        ("city", "VARCHAR(60)", "Delivery city"),
        ("country", "VARCHAR(20)", "Delivery country (ISO code)"),
    ], ["client_id"]),
    Table("inbound", "Expected and received deliveries, one row per delivery.", [
        ("inbound_id", "INTEGER", "Delivery number", PK),
        ("inbound_number", "VARCHAR(20)", "Reference on the paperwork", "NOT NULL UNIQUE"),
        ("client_id", "INTEGER", "Owner of the goods", REQ, "clients.client_id"),
        ("supplier_id", "INTEGER", "Sender", REQ, "suppliers.supplier_id"),
        ("inbound_status", "VARCHAR(15)", "EXPECTED, RECEIVING or COMPLETED", REQ),
        ("created_at", "TIMESTAMP", "When the delivery was announced", REQ),
        ("expected_date", "DATE", "Planned arrival day", REQ),
        ("arrived_at", "TIMESTAMP", "Truck at the dock"),
        ("completed_at", "TIMESTAMP", "Last pallet put away"),
        ("dock_location", "VARCHAR(20)", "Dock door used", "", "locations.location_code"),
    ], ["client_id", "expected_date"]),
    Table("inbound_lines", "What was on each delivery.", [
        ("inbound_line_id", "INTEGER", "Line id", PK),
        ("inbound_id", "INTEGER", "Delivery", REQ, "inbound.inbound_id"),
        ("line_number", "INTEGER", "Position on the delivery", REQ),
        ("item_id", "INTEGER", "Item", REQ, "items.item_id"),
        ("lot_number", "VARCHAR(20)", "Lot, for lot-controlled items"),
        ("expiry_date", "DATE", "Expiry date of the lot"),
        ("qty_expected", "INTEGER", "Announced units", REQ),
        ("qty_received", "INTEGER", "Counted units, empty until received"),
    ], ["inbound_id", "item_id"]),
    Table("shipments", "Trucks leaving the warehouse. One shipment carries many orders.", [
        ("shipment_id", "INTEGER", "Shipment number", PK),
        ("carrier_id", "INTEGER", "Carrier", REQ, "carriers.carrier_id"),
        ("staging_location", "VARCHAR(20)", "Lane it was loaded from", "", "locations.location_code"),
        ("scheduled_departure", "TIMESTAMP", "Planned time", REQ),
        ("actual_departure", "TIMESTAMP", "Real time", REQ),
        ("order_count", "INTEGER", "Orders on board"),
        ("weight_kg", "DECIMAL(10,2)", "Total weight"),
    ]),
    Table("orders", "Outbound orders, one row per order.", [
        ("order_id", "INTEGER", "Order number", PK),
        ("order_number", "VARCHAR(20)", "Reference the customer sees", "NOT NULL UNIQUE"),
        ("client_id", "INTEGER", "Client that sold it", REQ, "clients.client_id"),
        ("customer_id", "INTEGER", "Receiver", REQ, "customers.customer_id"),
        ("order_type", "VARCHAR(5)", "B2C or B2B", REQ),
        ("priority", "VARCHAR(10)", "STANDARD or EXPRESS", REQ),
        ("order_status", "VARCHAR(12)", "NEW, PICKED, SHIPPED or CANCELLED", REQ),
        ("created_at", "TIMESTAMP", "Order received", REQ),
        ("ship_by", "TIMESTAMP", "Promised to leave the warehouse before", REQ),
        ("pick_started_at", "TIMESTAMP", "First pick"),
        ("picked_at", "TIMESTAMP", "Last pick"),
        ("shipped_at", "TIMESTAMP", "Left the warehouse"),
        ("carrier_id", "INTEGER", "Carrier", "", "carriers.carrier_id"),
        ("shipment_id", "INTEGER", "Truck it left on", "", "shipments.shipment_id"),
        ("picker_id", "INTEGER", "Who picked it", "", "users.user_id"),
    ], ["client_id", "created_at", "customer_id"]),
    Table("order_lines", "What was ordered.", [
        ("order_line_id", "INTEGER", "Line id", PK),
        ("order_id", "INTEGER", "Order", REQ, "orders.order_id"),
        ("line_number", "INTEGER", "Position on the order", REQ),
        ("item_id", "INTEGER", "Item", REQ, "items.item_id"),
        ("qty_ordered", "INTEGER", "Units ordered", REQ),
        ("qty_picked", "INTEGER", "Units picked. Lower than ordered means a short pick", REQ),
        ("unit_price", "DECIMAL(10,2)", "Selling price in EUR"),
    ], ["order_id", "item_id"]),
    Table("transactions", "The log of everything that happened to stock. Units always leave from_location and enter to_location.", [
        ("transaction_id", "INTEGER", "Number, in time order", PK),
        ("transaction_at", "TIMESTAMP", "When it was finished, warehouse local time", REQ),
        ("transaction_type", "VARCHAR(10)",
         "OPENING, RECEIVE, PUTAWAY, REPLENISH, PICK, SHIP, COUNT, ADJUST, MOVE or RETURN", REQ),
        ("client_id", "INTEGER", "Owner of the goods", REQ, "clients.client_id"),
        ("item_id", "INTEGER", "Item", REQ, "items.item_id"),
        ("lot_number", "VARCHAR(20)", "Lot, for lot-controlled items"),
        ("from_location", "VARCHAR(20)", "Units left here. Empty when they came from outside", "", "locations.location_code"),
        ("to_location", "VARCHAR(20)", "Units arrived here. Empty when they left the warehouse", "", "locations.location_code"),
        ("quantity", "INTEGER", "Units moved, never negative. 0 for a COUNT, which moves nothing", REQ),
        ("user_id", "INTEGER", "Who did it", REQ, "users.user_id"),
        ("order_id", "INTEGER", "Order, for PICK, SHIP and RETURN", "", "orders.order_id"),
        ("order_line_id", "INTEGER", "Order line", "", "order_lines.order_line_id"),
        ("inbound_id", "INTEGER", "Delivery, for RECEIVE and its PUTAWAY", "", "inbound.inbound_id"),
        ("shipment_id", "INTEGER", "Truck, for SHIP", "", "shipments.shipment_id"),
        ("reason_code", "VARCHAR(20)", "Why, for ADJUST, MOVE and OPENING"),
        ("expected_qty", "INTEGER", "COUNT only: units the system expected"),
        ("counted_qty", "INTEGER", "COUNT only: units found"),
        ("duration_seconds", "INTEGER", "Working time, travel included"),
    ], ["transaction_at", "item_id", "user_id", "order_id", "from_location", "to_location"]),
    Table("inventory", "Stock on hand when the dataset ends. It equals the sum of all transactions.", [
        ("inventory_id", "INTEGER", "Row number", PK),
        ("location_code", "VARCHAR(20)", "Where", REQ, "locations.location_code"),
        ("item_id", "INTEGER", "What", REQ, "items.item_id"),
        ("lot_number", "VARCHAR(20)", "Lot, for lot-controlled items"),
        ("expiry_date", "DATE", "Expiry date of the lot"),
        ("quantity", "INTEGER", "Units on hand", REQ),
        ("last_movement_at", "TIMESTAMP", "Last time this location was touched"),
    ], ["location_code", "item_id"]),
    Table("daily_stock", "End-of-day stock per client, handy for storage invoices and trends.", [
        ("snapshot_id", "INTEGER", "Row number", PK),
        ("snapshot_date", "DATE", "Day", REQ),
        ("client_id", "INTEGER", "Client", REQ, "clients.client_id"),
        ("locations_used", "INTEGER", "Racking locations with stock", REQ),
        ("units", "INTEGER", "Units in the racking", REQ),
        ("volume_m3", "DECIMAL(10,2)", "Volume of those units"),
        ("stock_value", "DECIMAL(14,2)", "Value at cost in EUR"),
    ], ["snapshot_date"]),
]
BY_NAME = {t.name: t for t in TABLES}

# items and locations point at each other's neighbours, so load order matters for strict databases.
LOAD_ORDER = ["dataset_info", "clients", "suppliers", "aisles", "locations", "items", "users", "shifts", "carriers",
              "customers", "inbound", "inbound_lines", "shipments", "orders", "order_lines", "transactions",
              "inventory", "daily_stock"]

VIEWS = {
    "v_transactions": ("The transaction log with names filled in, so you can start without joins.", """
SELECT t.transaction_id, t.transaction_at, t.transaction_type, c.client_name, i.sku, i.sku_name, i.category,
       t.lot_number, t.from_location, t.to_location, t.quantity, u.username, u.user_role, u.shift_name,
       t.order_id, t.inbound_id, t.reason_code, t.expected_qty, t.counted_qty, t.duration_seconds
FROM transactions t
JOIN items i ON i.item_id = t.item_id
JOIN clients c ON c.client_id = t.client_id
JOIN users u ON u.user_id = t.user_id"""),
    "v_stock": ("Stock on hand with item, client and location details.", """
SELECT n.location_code, l.location_type, l.zone, l.aisle, l.rack_level, l.bin, l.is_blocked, c.client_name,
       i.sku, i.sku_name, i.category, i.abc_class, n.lot_number, n.expiry_date, n.quantity,
       n.quantity * i.unit_cost AS stock_value
FROM inventory n
JOIN items i ON i.item_id = n.item_id
JOIN clients c ON c.client_id = i.client_id
JOIN locations l ON l.location_code = n.location_code"""),
    "v_order_lines": ("Order lines with order, client and item details.", """
SELECT ol.order_line_id, o.order_id, o.order_number, o.order_type, o.priority, o.order_status, o.created_at,
       o.ship_by, o.shipped_at, c.client_name, i.sku, i.sku_name, i.category, ol.qty_ordered, ol.qty_picked,
       ol.unit_price, ol.qty_picked * ol.unit_price AS line_value
FROM order_lines ol
JOIN orders o ON o.order_id = ol.order_id
JOIN items i ON i.item_id = ol.item_id
JOIN clients c ON c.client_id = o.client_id"""),
}


def create_table_sql(table, dialect="sqlite"):
    lines = []
    for c in table.columns:
        type_ = c.sql_type
        if dialect == "mysql" and type_ == "TIMESTAMP":
            type_ = "DATETIME"
        lines.append(f"  {c.name} {type_} {c.flags}".rstrip())
    for c in table.columns:
        if c.ref:
            other, column = c.ref.split(".")
            lines.append(f"  FOREIGN KEY ({c.name}) REFERENCES {other} ({column})")
    return f"CREATE TABLE {table.name} (\n" + ",\n".join(lines) + "\n)"


def index_sql(table):
    return [f"CREATE INDEX ix_{table.name}_{c} ON {table.name} ({c})" for c in table.indexes]


def view_sql(name):
    return f"CREATE VIEW {name} AS{VIEWS[name][1]}"
