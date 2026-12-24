# Data dictionary

## dataset_info

How this dataset was made: name, seed, settings and row counts.

| Column | Type | Meaning |
|---|---|---|
| `info_key` | VARCHAR(60) | Name of the setting. Primary key. |
| `info_value` | TEXT | Its value. |

## clients

Companies whose goods are stored here (this is a third-party warehouse).

| Column | Type | Meaning |
|---|---|---|
| `client_id` | INTEGER | Client number. Primary key. |
| `client_code` | VARCHAR(10) | Short code, also the start of every SKU. |
| `client_name` | VARCHAR(100) | Company name. |
| `industry` | VARCHAR(60) | What they sell. |
| `city` | VARCHAR(60) | Head office city. |
| `country` | CHAR(2) | Head office country (ISO code). |
| `contact_email` | VARCHAR(120) | Contact address (example.com, never real). |
| `contract_start` | DATE | First day of the contract. |
| `storage_rate` | DECIMAL(8,3) | EUR per occupied location per day. |
| `inbound_rate` | DECIMAL(8,2) | EUR per pallet or carton stack received. |
| `pick_rate` | DECIMAL(8,2) | EUR per order line picked. |
| `sla_target_pct` | DECIMAL(5,2) | Promised share of orders shipped on time. |
| `is_active` | 0/1 | 1 while the contract runs. |

## suppliers

Vendors that send goods to the warehouse on behalf of a client.

| Column | Type | Meaning |
|---|---|---|
| `supplier_id` | INTEGER | Supplier number. Primary key. |
| `client_id` | INTEGER | Client this supplier delivers for. Points to `clients.client_id`. |
| `supplier_name` | VARCHAR(100) | Company name. |
| `country` | CHAR(2) | Ships from (ISO code). |
| `lead_time_days` | INTEGER | Agreed days from order to delivery. |

## items

Item master: one row per SKU.

| Column | Type | Meaning |
|---|---|---|
| `item_id` | INTEGER | Item number. Primary key. |
| `sku` | VARCHAR(30) | Stock keeping unit code. |
| `sku_name` | VARCHAR(120) | Short product name. |
| `sku_description` | VARCHAR(255) | Longer description. |
| `client_id` | INTEGER | Owner of the goods. Points to `clients.client_id`. |
| `supplier_id` | INTEGER | Usual supplier. Points to `suppliers.supplier_id`. |
| `category` | VARCHAR(40) | Product category. |
| `abc_class` | CHAR(1) | A = fast mover, B = medium, C = slow. Set at the last review, so not always still true. |
| `barcode` | VARCHAR(13) | EAN-13 in the in-store range (starts with 2), with a valid check digit. |
| `length_cm` | DECIMAL(8,1) | One unit, longest side. |
| `width_cm` | DECIMAL(8,1) | One unit, width. |
| `height_cm` | DECIMAL(8,1) | One unit, height. |
| `weight_kg` | DECIMAL(9,3) | One unit, gross weight. |
| `units_per_case` | INTEGER | Units in one case. |
| `units_per_pallet` | INTEGER | Units on a full pallet. |
| `storage_class` | VARCHAR(10) | Zone it must be kept in: SHELVING, PALLET, CHILLED or HAZMAT. |
| `is_fragile` | 0/1 | 1 = handle with care. |
| `is_hazmat` | 0/1 | 1 = dangerous goods. |
| `hazard_class` | VARCHAR(60) | Dangerous goods class, empty for normal goods. |
| `is_lot_controlled` | 0/1 | 1 = tracked by lot and expiry date. |
| `shelf_life_days` | INTEGER | Days from production to expiry, for lot-controlled items. |
| `unit_cost` | DECIMAL(10,2) | Purchase cost in EUR. |
| `unit_price` | DECIMAL(10,2) | Selling price in EUR. |
| `home_location` | VARCHAR(20) | Fixed pick location. Points to `locations.location_code`. |
| `pick_min_qty` | INTEGER | Replenish the pick location at or below this quantity. |
| `pick_max_qty` | INTEGER | Units that fit in the pick location. |
| `reorder_point` | INTEGER | Order more when stock plus open orders drops to this. |
| `reorder_qty` | INTEGER | Usual purchase quantity. |
| `item_status` | VARCHAR(15) | ACTIVE or DISCONTINUED. |
| `created_on` | DATE | Day the SKU was set up. |

## aisles

One row per aisle: how the racking is set up.

| Column | Type | Meaning |
|---|---|---|
| `aisle` | INTEGER | Aisle number. Primary key. |
| `zone` | VARCHAR(10) | SHELVING, PALLET, CHILLED or HAZMAT. |
| `rack_type` | VARCHAR(40) | Kind of racking. |
| `first_bin` | INTEGER | First bin number. Aisles that start later leave open floor before it. |
| `last_bin` | INTEGER | Last bin number. |
| `levels` | INTEGER | Levels, counted from the floor. |
| `is_open` | 0/1 | 0 = closed, nothing is stored there. |
| `x_m` | DECIMAL(8,2) | Centre of the aisle on the floor plan, metres from the left wall. |
| `length_m` | DECIMAL(8,2) | Length of the racking in metres. |

## locations

Every place stock can be. Racking codes read aisle-level-bin, like 001-02-0045.

| Column | Type | Meaning |
|---|---|---|
| `location_id` | INTEGER | Location number. Primary key. |
| `location_code` | VARCHAR(20) | The label on the rack. |
| `location_type` | VARCHAR(10) | PICK, RESERVE, DOCK, STAGING or RETURNS. |
| `zone` | VARCHAR(10) | Storage zone, or FLOOR for docks and staging. |
| `aisle` | INTEGER | Aisle number, empty on the floor. Points to `aisles.aisle`. |
| `rack_level` | INTEGER | Level, 1 is the floor level. |
| `bin` | INTEGER | Bin number. Odd bins are on the left, even bins on the right. |
| `width_cm` | INTEGER | Inside width. |
| `depth_cm` | INTEGER | Inside depth. |
| `height_cm` | INTEGER | Inside height. |
| `max_weight_kg` | INTEGER | Weight limit. |
| `is_blocked` | 0/1 | 1 = may not be used. |
| `block_reason` | VARCHAR(30) | Why it is blocked. |
| `x_m` | DECIMAL(8,2) | Floor plan position, metres from the left wall. |
| `y_m` | DECIMAL(8,2) | Floor plan position, metres from the dock side. |
| `z_m` | DECIMAL(8,2) | Height of the shelf above the floor in metres. |
| `pick_sequence` | INTEGER | Walking order for pickers: up one aisle, down the next. |

## users

People who work in the warehouse system.

| Column | Type | Meaning |
|---|---|---|
| `user_id` | INTEGER | User number. Primary key. |
| `username` | VARCHAR(40) | Login name. |
| `first_name` | VARCHAR(40) | First name (made up). |
| `last_name` | VARCHAR(40) | Last name (made up). |
| `email` | VARCHAR(120) | Address (example.com, never real). |
| `user_role` | VARCHAR(25) | PICKER, REACH_DRIVER, RECEIVER, LOADER, INVENTORY, SUPERVISOR, an office role or SYSTEM. |
| `shift_name` | VARCHAR(10) | EARLY (06:00-14:00) or LATE (14:00-22:00). |
| `contract_type` | VARCHAR(10) | FULL_TIME or PART_TIME (three days a week). |
| `equipment` | VARCHAR(30) | What they usually work with. |
| `hourly_cost` | DECIMAL(8,2) | Employer cost per hour in EUR. |
| `hired_on` | DATE | First working day. |
| `left_on` | DATE | Last working day, empty if still employed. |
| `is_active` | 0/1 | 1 = can log in. |

## shifts

Clocked hours: one row per person per day worked.

| Column | Type | Meaning |
|---|---|---|
| `shift_id` | INTEGER | Shift number. Primary key. |
| `user_id` | INTEGER | Who worked. Points to `users.user_id`. |
| `shift_date` | DATE | Working day. |
| `clock_in` | TIMESTAMP | Start. |
| `clock_out` | TIMESTAMP | End, empty if still at work. |
| `break_minutes` | INTEGER | Unpaid break. |

## carriers

Transport companies that collect outbound orders.

| Column | Type | Meaning |
|---|---|---|
| `carrier_id` | INTEGER | Carrier number. Primary key. |
| `carrier_name` | VARCHAR(60) | Company name. |
| `service_level` | VARCHAR(20) | PARCEL, EXPRESS or FREIGHT. |
| `cost_per_order` | DECIMAL(8,2) | Base cost in EUR. |
| `cost_per_kg` | DECIMAL(8,3) | Extra cost per kg in EUR. |

## customers

Who the clients' orders are sent to.

| Column | Type | Meaning |
|---|---|---|
| `customer_id` | INTEGER | Customer number. Primary key. |
| `client_id` | INTEGER | Client they buy from. Points to `clients.client_id`. |
| `customer_name` | VARCHAR(100) | Person or shop (made up). |
| `customer_type` | VARCHAR(5) | B2C (consumer) or B2B (shop). |
| `city` | VARCHAR(60) | Delivery city. |
| `country` | VARCHAR(20) | Delivery country (ISO code). |

## inbound

Expected and received deliveries, one row per delivery.

| Column | Type | Meaning |
|---|---|---|
| `inbound_id` | INTEGER | Delivery number. Primary key. |
| `inbound_number` | VARCHAR(20) | Reference on the paperwork. |
| `client_id` | INTEGER | Owner of the goods. Points to `clients.client_id`. |
| `supplier_id` | INTEGER | Sender. Points to `suppliers.supplier_id`. |
| `inbound_status` | VARCHAR(15) | EXPECTED, RECEIVING or COMPLETED. |
| `created_at` | TIMESTAMP | When the delivery was announced. |
| `expected_date` | DATE | Planned arrival day. |
| `arrived_at` | TIMESTAMP | Truck at the dock. |
| `completed_at` | TIMESTAMP | Last pallet put away. |
| `dock_location` | VARCHAR(20) | Dock door used. Points to `locations.location_code`. |

## inbound_lines

What was on each delivery.

| Column | Type | Meaning |
|---|---|---|
| `inbound_line_id` | INTEGER | Line id. Primary key. |
| `inbound_id` | INTEGER | Delivery. Points to `inbound.inbound_id`. |
| `line_number` | INTEGER | Position on the delivery. |
| `item_id` | INTEGER | Item. Points to `items.item_id`. |
| `lot_number` | VARCHAR(20) | Lot, for lot-controlled items. |
| `expiry_date` | DATE | Expiry date of the lot. |
| `qty_expected` | INTEGER | Announced units. |
| `qty_received` | INTEGER | Counted units, empty until received. |

## shipments

Trucks leaving the warehouse. One shipment carries many orders.

| Column | Type | Meaning |
|---|---|---|
| `shipment_id` | INTEGER | Shipment number. Primary key. |
| `carrier_id` | INTEGER | Carrier. Points to `carriers.carrier_id`. |
| `staging_location` | VARCHAR(20) | Lane it was loaded from. Points to `locations.location_code`. |
| `scheduled_departure` | TIMESTAMP | Planned time. |
| `actual_departure` | TIMESTAMP | Real time. |
| `order_count` | INTEGER | Orders on board. |
| `weight_kg` | DECIMAL(10,2) | Total weight. |

## orders

Outbound orders, one row per order.

| Column | Type | Meaning |
|---|---|---|
| `order_id` | INTEGER | Order number. Primary key. |
| `order_number` | VARCHAR(20) | Reference the customer sees. |
| `client_id` | INTEGER | Client that sold it. Points to `clients.client_id`. |
| `customer_id` | INTEGER | Receiver. Points to `customers.customer_id`. |
| `order_type` | VARCHAR(5) | B2C or B2B. |
| `priority` | VARCHAR(10) | STANDARD or EXPRESS. |
| `order_status` | VARCHAR(12) | NEW, PICKED, SHIPPED or CANCELLED. |
| `created_at` | TIMESTAMP | Order received. |
| `ship_by` | TIMESTAMP | Promised to leave the warehouse before. |
| `pick_started_at` | TIMESTAMP | First pick. |
| `picked_at` | TIMESTAMP | Last pick. |
| `shipped_at` | TIMESTAMP | Left the warehouse. |
| `carrier_id` | INTEGER | Carrier. Points to `carriers.carrier_id`. |
| `shipment_id` | INTEGER | Truck it left on. Points to `shipments.shipment_id`. |
| `picker_id` | INTEGER | Who picked it. Points to `users.user_id`. |

## order_lines

What was ordered.

| Column | Type | Meaning |
|---|---|---|
| `order_line_id` | INTEGER | Line id. Primary key. |
| `order_id` | INTEGER | Order. Points to `orders.order_id`. |
| `line_number` | INTEGER | Position on the order. |
| `item_id` | INTEGER | Item. Points to `items.item_id`. |
| `qty_ordered` | INTEGER | Units ordered. |
| `qty_picked` | INTEGER | Units picked. Lower than ordered means a short pick. |
| `unit_price` | DECIMAL(10,2) | Selling price in EUR. |

## transactions

The log of everything that happened to stock. Units always leave from_location and enter to_location.

| Column | Type | Meaning |
|---|---|---|
| `transaction_id` | INTEGER | Number, in time order. Primary key. |
| `transaction_at` | TIMESTAMP | When it was finished, warehouse local time. |
| `transaction_type` | VARCHAR(10) | OPENING, RECEIVE, PUTAWAY, REPLENISH, PICK, SHIP, COUNT, ADJUST, MOVE or RETURN. |
| `client_id` | INTEGER | Owner of the goods. Points to `clients.client_id`. |
| `item_id` | INTEGER | Item. Points to `items.item_id`. |
| `lot_number` | VARCHAR(20) | Lot, for lot-controlled items. |
| `from_location` | VARCHAR(20) | Units left here. Empty when they came from outside. Points to `locations.location_code`. |
| `to_location` | VARCHAR(20) | Units arrived here. Empty when they left the warehouse. Points to `locations.location_code`. |
| `quantity` | INTEGER | Units moved, never negative. 0 for a COUNT, which moves nothing. |
| `user_id` | INTEGER | Who did it. Points to `users.user_id`. |
| `order_id` | INTEGER | Order, for PICK, SHIP and RETURN. Points to `orders.order_id`. |
| `order_line_id` | INTEGER | Order line. Points to `order_lines.order_line_id`. |
| `inbound_id` | INTEGER | Delivery, for RECEIVE and its PUTAWAY. Points to `inbound.inbound_id`. |
| `shipment_id` | INTEGER | Truck, for SHIP. Points to `shipments.shipment_id`. |
| `reason_code` | VARCHAR(20) | Why, for ADJUST, MOVE and OPENING. |
| `expected_qty` | INTEGER | COUNT only: units the system expected. |
| `counted_qty` | INTEGER | COUNT only: units found. |
| `duration_seconds` | INTEGER | Working time, travel included. |

## inventory

Stock on hand when the dataset ends. It equals the sum of all transactions.

| Column | Type | Meaning |
|---|---|---|
| `inventory_id` | INTEGER | Row number. Primary key. |
| `location_code` | VARCHAR(20) | Where. Points to `locations.location_code`. |
| `item_id` | INTEGER | What. Points to `items.item_id`. |
| `lot_number` | VARCHAR(20) | Lot, for lot-controlled items. |
| `expiry_date` | DATE | Expiry date of the lot. |
| `quantity` | INTEGER | Units on hand. |
| `last_movement_at` | TIMESTAMP | Last time this location was touched. |

## daily_stock

End-of-day stock per client, handy for storage invoices and trends.

| Column | Type | Meaning |
|---|---|---|
| `snapshot_id` | INTEGER | Row number. Primary key. |
| `snapshot_date` | DATE | Day. |
| `client_id` | INTEGER | Client. Points to `clients.client_id`. |
| `locations_used` | INTEGER | Racking locations with stock. |
| `units` | INTEGER | Units in the racking. |
| `volume_m3` | DECIMAL(10,2) | Volume of those units. |
| `stock_value` | DECIMAL(14,2) | Value at cost in EUR. |

# Views

- `v_transactions`: The transaction log with names filled in, so you can start without joins.
- `v_stock`: Stock on hand with item, client and location details.
- `v_order_lines`: Order lines with order, client and item details.

