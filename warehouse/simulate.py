"""Runs the warehouse day by day and writes down everything that happens.

Nothing is invented row by row. Trucks arrive, drivers put pallets away, orders come in,
pickers walk and pick, pick locations run low and get replenished, trucks leave. The
transaction log is what those people did, so stock always adds up:

    stock in a location = everything that went in - everything that came out

and it is never negative at any moment. Same settings + same seed = the same data.

Two rules keep the log correct although people work in parallel:
  * units may only leave a location after the moment they arrived there (`last_in`)
  * a count happens after everything else that happened to that location that day
"""
import heapq
import json
import math
import os
import random
import sqlite3
from bisect import bisect
from collections import defaultdict
from datetime import datetime, timedelta
from itertools import accumulate

from . import catalog, layout, schema

VERSION = "1.0.0"
DAY = 86400
HOUR = 3600
CLOCK = [f"{h:02d}:{m:02d}:{s:02d}" for h in range(24) for m in range(60) for s in range(60)]
WEEKDAY = {"B2C": [1.15, 1.05, 1.0, .95, 1.0, .85, .95], "B2B": [1.35, 1.25, 1.1, 1.0, .8, 0, 0]}
# Share of orders per hour of the day.
HOURS = {"B2C": [1, .5, .3, .2, .3, .8, 1.5, 2.5, 3.5, 5, 6, 6, 6, 5.5, 5, 5, 5, 5, 5.5, 7, 8.5, 8, 5, 2.5],
         "B2B": [0, 0, 0, 0, 0, 1, 4, 10, 16, 17, 14, 11, 7, 7, 6, 4, 2, 1, 0, 0, 0, 0, 0, 0]}
NO_EXPIRY = 10 ** 9


class Cancelled(Exception):
    pass


class Item:
    """One SKU and its live stock position."""
    __slots__ = ("id", "client", "supplier", "category", "cls", "l", "w", "h", "kg", "vol", "cost", "price", "upc", "upp",
                 "life", "home", "lo", "hi", "rop", "qty", "daily", "weight", "stop", "reserve", "on_hand", "on_order", "row")


class Worker:
    __slots__ = ("id", "role", "shift", "days", "speed", "start", "end", "free", "x", "y", "broke", "first_day", "last_day", "row")


class Order:
    __slots__ = ("id", "client", "customer", "type", "priority", "created", "due", "lines", "carrier", "tries", "started",
                 "picked", "picker", "kg", "status", "shipment", "shipped")


class Simulation:
    def __init__(self, cfg, path, progress=None):
        self.cfg, self.path = cfg, path
        self.progress = progress or (lambda share, text: None)
        self.rng = random.Random(cfg.seed)
        self.mistake = {"few": .4, "typical": 1.0, "many": 3.0}[cfg.mistakes]
        self.log, self.next_tx = [], 1
        self.ids = defaultdict(int)
        self.rows = defaultdict(list)
        self.day_names = [(cfg.first_day + timedelta(days=i)).isoformat() for i in range(-1, cfg.days + 60)]

    # ------------------------------------------------------------------ helpers
    def stamp(self, t):
        if t is None:
            return None
        t = int(t)
        return f"{self.day_names[t // DAY + 1]} {CLOCK[t % DAY]}"

    def day_name(self, day):
        return (self.cfg.first_day + timedelta(days=day)).isoformat()

    def new_id(self, table):
        self.ids[table] += 1
        return self.ids[table]

    def add(self, table, row):
        self.rows[table].append(row)

    def write(self, table):
        rows = self.rows.pop(table, None)
        if rows:
            self.con.executemany(schema.BY_NAME[table].insert_sql(), rows)

    def dicts(self, table, dicts):
        names = schema.BY_NAME[table].names
        self.rows[table].extend(tuple(d.get(n) for n in names) for d in dicts)

    def tx(self, t, kind, item, lot, src, dst, qty, user, order=None, line=None, inbound=None, shipment=None,
           reason=None, expected=None, counted=None, secs=None):
        self.log.append((int(t), kind, item.client, item.id, self.lots[lot][0], src, dst, qty, user, order, line, inbound,
                         shipment, reason, expected, counted, None if secs is None else max(1, int(secs))))

    def flush_log(self, before):
        """Write finished transactions in time order, keep the ones after `before`."""
        self.log.sort(key=lambda r: r[0])
        cut = bisect(self.log, before, key=lambda r: r[0]) if self.log else 0
        ready, self.log = self.log[:cut], self.log[cut:]
        n, stamp = self.next_tx, self.stamp
        self.con.executemany(self.tx_sql, ((n + i, stamp(r[0])) + r[1:] for i, r in enumerate(ready)))
        self.next_tx += len(ready)

    # ------------------------------------------------------------------ set-up
    def run(self):
        for leftover in (self.path, self.path + "-journal"):
            if os.path.exists(leftover):
                os.remove(leftover)
        self.con = sqlite3.connect(self.path, isolation_level=None)
        try:
            for pragma in ("journal_mode=OFF", "synchronous=OFF", "locking_mode=EXCLUSIVE", "cache_size=-64000"):
                self.con.execute(f"PRAGMA {pragma}")
            for name in schema.LOAD_ORDER:
                self.con.execute(schema.create_table_sql(schema.BY_NAME[name]))
            self.tx_sql = schema.BY_NAME["transactions"].insert_sql()
            self.con.execute("BEGIN")
            self.progress(.01, "Putting up the racking")
            self.setup_locations()
            self.setup_items()
            self.setup_people()
            self.setup_customers()
            self.opening_stock()
            for day in range(self.cfg.days):
                self.run_day(day)
                self.progress(.04 + .84 * (day + 1) / self.cfg.days,
                              f"Working through {self.day_name(day)} ({day + 1} of {self.cfg.days} days)")
            self.finish()
        finally:
            self.con.close()
        return self.path

    def setup_locations(self):
        self.aisles, self.locs = layout.build(self.cfg)
        n = len(self.locs)
        self.code = [l["location_code"] for l in self.locs]
        self.x, self.y = [l["x_m"] for l in self.locs], [l["y_m"] for l in self.locs]
        self.seq = [l["pick_sequence"] or 0 for l in self.locs]
        self.aisle_of = [l["aisle"] for l in self.locs]
        self.stock = [None] * n                 # list of [lot, units], oldest expiry first
        self.owner = [None] * n                 # the item in it
        self.last_in, self.last_any = [-DAY] * n, [-DAY] * n
        self.coming = defaultdict(list)         # pick location -> stock on its way: [time, lot, units, tx arguments]
        self.far_end = max(self.y) + 2
        self.free = defaultdict(list)
        self.faces = defaultdict(list)
        for i, l in enumerate(self.locs):
            if l["is_blocked"] or l["zone"] == "FLOOR":
                continue
            (self.faces if l["location_type"] == "PICK" else self.free)[l["zone"]].append(i)
        self.docks = [i for i, l in enumerate(self.locs) if l["location_type"] == "DOCK"]
        self.stages = [i for i, l in enumerate(self.locs) if l["location_type"] == "STAGING"]
        self.returns = next(i for i, l in enumerate(self.locs) if l["location_type"] == "RETURNS")
        self.floor = defaultdict(int)           # (location, item id, lot) -> units on docks, staging and returns
        self.lots = [(None, None, NO_EXPIRY)]   # lot 0 means "no lot": number, expiry date, expiry day
        self.lot_places = []                    # heap of (expiry day, location, lot)
        self.reserve_total = sum(len(v) for v in self.free.values())

    def setup_items(self):
        cfg, rng = self.cfg, self.rng
        clients = catalog.CLIENTS[:cfg.clients]
        self.clients = []
        for n, (code, name, industry, city, country, cats, share, b2c) in enumerate(clients, 1):
            self.clients.append({"id": n, "code": code, "cats": cats, "share": share, "b2c": b2c, "items": []})
            self.add("clients", (n, code, name, industry, city, country, f"logistics@{name.lower().replace(' ', '-')}.example.com",
                                 (cfg.first_day - timedelta(days=rng.randint(200, 2400))).isoformat(),
                                 round(rng.uniform(.18, .38), 3), round(rng.uniform(2.8, 5.5), 2), round(rng.uniform(.45, 1.1), 2),
                                 rng.choice([95, 96, 97, 98]), 1))
        suppliers = defaultdict(list)
        names = [f"{a} {b}" for a in catalog.SUPPLIER_A for b in catalog.SUPPLIER_B]
        rng.shuffle(names)
        self.suppliers = []
        for c in self.clients:
            for _ in range(rng.randint(2, 5)):
                country, lead = rng.choice(catalog.SUPPLIER_COUNTRIES)
                sid = len(self.suppliers) + 1
                lead = max(2, lead + rng.randint(-1, 2))
                self.suppliers.append({"id": sid, "client": c["id"], "lead": lead, "late": rng.choice([.03, .08, .1, .3]),
                                       "days": sorted(rng.sample(range(5), 2)), "items": []})
                suppliers[c["id"]].append(sid)
                self.add("suppliers", (sid, c["id"], names[sid % len(names)], country, lead))

        # What can go where: small things on shelves, the rest on pallets.
        room = {z: int(len(f) * .92) for z, f in self.faces.items()}
        if not self.free["CHILLED"]:
            room["CHILLED"] = 0
        if not self.free["HAZMAT"]:
            room["HAZMAT"] = 0
        choices = {c["id"]: self.variants(c) for c in self.clients}
        # A tiny chilled or hazmat zone should not swallow the whole assortment.
        room["CHILLED"], room["HAZMAT"] = min(room.get("CHILLED", 0), cfg.skus // 6 + 1), min(room.get("HAZMAT", 0), cfg.skus // 10 + 1)
        self.items = []
        shares = [c["share"] for c in self.clients]
        misses = 0
        while len(self.items) < cfg.skus and misses < 4000:
            client = rng.choices(self.clients, shares)[0]
            options = choices[client["id"]]
            pick = next((k for k in range(min(30, len(options))) if room.get(options[-1 - k][0], 0) > 0), None)
            if pick is None:
                if not any(room.get(o[0], 0) > 0 for o in options):
                    options.clear()
                    if not any(choices.values()) or not any(v > 0 for v in room.values()):
                        break
                misses += 1
                if options:
                    rng.shuffle(options)
                continue
            cls, category, product, variant, edition = options.pop(-1 - pick)
            room[cls] -= 1
            self.items.append(self.new_item(client, cls, category, product, variant, edition, rng.choice(suppliers[client["id"]])))
        if len(self.items) < 5:
            raise ValueError("There is no room for items in this layout. Add aisles or bins.")
        self.by_id = [None] + self.items
        self.demand_and_policy()
        self.slot_items()

    def variants(self, client):
        out = []
        for category in client["cats"]:
            for product in catalog.PRODUCTS[category]:
                name, l, w, h, kg, cost, upc, variants, about, flags = product
                hazard = flags.lstrip("FC") if flags[:1] != "L" and "L" not in flags else ""
                cls = ("CHILLED" if "C" in flags else "HAZMAT" if hazard in catalog.STORE_WITH_HAZMAT
                       else "SHELVING" if l * w * h < 4500 and kg < 2.5 and max(l, w, h) <= 42 else "PALLET")
                if cls == "SHELVING" and not self.faces["SHELVING"]:
                    cls = "PALLET"
                for v in variants:
                    out += [(cls, category, product, v, e) for e in ("",) + (catalog.FOOD_EDITIONS if "L" in flags else catalog.EDITIONS)]
        # Base products first (they are popped from the end), special editions only when there are many SKUs.
        self.rng.shuffle(out)
        out.sort(key=lambda o: o[4] != "", reverse=True)
        return out

    def new_item(self, client, cls, category, product, variant, edition, supplier):
        rng, cfg = self.rng, self.cfg
        name, l, w, h, kg, cost, upc, _, about, flags = product
        it = Item()
        it.id, it.client, it.supplier, it.category, it.cls = len(self.items) + 1, client["id"], supplier, category, cls
        scale = rng.uniform(.94, 1.08) if edition else 1
        it.l, it.w, it.h = (round(d * scale, 1) for d in (l, w, h))
        it.kg = round(kg * scale ** 3, 3)
        it.vol = it.l * it.w * it.h
        it.cost = round(cost * rng.uniform(.9, 1.15) * (1.3 if edition in ("Pro", "organic", "premium") else 1), 2)
        it.price = max(.5, math.ceil(it.cost * rng.uniform(1.6, 2.6)) - .05)
        it.upc = upc
        life = flags.split("L")[1] if "L" in flags else ""
        it.life = int(life) if life else 0
        # A pallet: 120 x 80 cm, goods up to 140 cm high, 85% used, at most 750 kg.
        fit = min(1_344_000 * (.4 if cls == "CHILLED" else .85) / it.vol, 750 / it.kg)   # chilled goods are stacked low
        it.upp = max(upc, int(fit // upc) * upc)
        it.reserve, it.on_hand, it.on_order, it.stop = [], 0, 0, NO_EXPIRY
        hazard = "" if it.life else flags.lstrip("FC")
        sku = f"{client['code']}-{category[:3].upper()}-{it.id:05d}"
        title = f"{name}, {variant}" + (f" ({edition})" if edition else "")
        body = f"2{rng.randint(0, 99999999999):011d}"
        check = (10 - sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(body)) % 10) % 10
        created = cfg.first_day - timedelta(days=rng.randint(30, 1500))
        it.row = {"item_id": it.id, "sku": sku, "sku_name": title,
                  "sku_description": f"{about}. Packed {upc} per case." if upc > 1 else f"{about}. Sold in its own carton.",
                  "client_id": it.client, "supplier_id": supplier, "category": category, "barcode": body + str(check),
                  "length_cm": it.l, "width_cm": it.w, "height_cm": it.h, "weight_kg": it.kg, "units_per_case": upc,
                  "units_per_pallet": it.upp, "storage_class": cls, "is_fragile": int("F" in flags), "is_hazmat": int(bool(hazard)),
                  "hazard_class": catalog.HAZARDS.get(hazard), "is_lot_controlled": int(bool(it.life)),
                  "shelf_life_days": it.life or None, "unit_cost": it.cost, "unit_price": round(it.price, 2),
                  "item_status": "ACTIVE", "created_on": created.isoformat()}
        client["items"].append(it)
        self.suppliers[supplier - 1]["items"].append(it)
        return it

    def demand_and_policy(self):
        """A few items sell a lot, most sell a little. Stock levels follow from that."""
        cfg, rng = self.cfg, self.rng
        self.clients = [c for c in self.clients if c["items"]]
        total_share = sum(c["share"] for c in self.clients)
        lines = 0
        for c in self.clients:
            ranked = c["items"][:]
            rng.shuffle(ranked)
            for rank, it in enumerate(ranked):
                it.weight = (rank + 1.5) ** -.95 * rng.uniform(.6, 1.5) * (1.6 if it.cls == "CHILLED" else 1)
                if rng.random() < .03 and rank > 3:
                    it.weight = 0                               # never sells: dead stock
                elif rng.random() < .04 and rank > 3:
                    it.stop = rng.randint(cfg.days // 5, cfg.days)  # taken out of the range on this day
                    it.row["item_status"] = "DISCONTINUED"
            total = sum(i.weight for i in c["items"])
            orders = cfg.orders_per_day * c["share"] / total_share
            per_day = {"B2C": orders * c["b2c"] * 1.9, "B2B": orders * (1 - c["b2c"]) * 7.5 * 5 / 7}
            lines += sum(per_day.values())
            for it in c["items"]:
                share = it.weight / total
                it.daily = share * (per_day["B2C"] * 1.25 + per_day["B2B"] * self.shop_cases(it) * it.upc)
            c["orders"] = orders
        self.lines_per_day = lines

        # A = the items behind the first 80% of order lines, B = the next 15%, C = the rest. Some are out of date.
        shares = {c["id"]: c["orders"] * (c["b2c"] * 1.9 + (1 - c["b2c"]) * 5.4) / sum(i.weight for i in c["items"]) for c in self.clients}
        total, before = sum(i.weight * shares[i.client] for i in self.items), 0
        for it in sorted(self.items, key=lambda i: -i.weight * shares[i.client]):
            real = "A" if before < total * .8 and it.weight else "B" if before < total * .95 and it.weight else "C"
            before += it.weight * shares[it.client]
            it.row["abc_class"] = rng.choice("ABC") if rng.random() < .08 else real

        # How much fits in the pick location, and when to top it up.
        for it in self.items:
            if it.cls == "SHELVING":
                it.hi = max(it.upc, int(min(60 * 45 * 38 * .75 / it.vol, 60 / it.kg) // it.upc) * it.upc)
                it.lo = max(1, int(it.hi * .25))
            else:
                it.hi, it.lo = max(int(it.upp * 1.3), it.upp + it.upc), max(1, int(it.upp * .25))

        # Small things that sell fast would empty a shelf bin twice a day: give those a pallet location.
        space = int(len(self.faces["PALLET"]) * .95) - sum(i.cls == "PALLET" for i in self.items)
        for it in sorted((i for i in self.items if i.cls == "SHELVING"), key=lambda i: -i.daily / i.hi):
            if space <= 0 or it.daily < it.hi * .22:
                break
            it.cls = it.row["storage_class"] = "PALLET"
            it.hi, it.lo = max(int(it.upp * 1.3), it.upp + it.upc), max(1, int(it.upp * .2))
            space -= 1

        # Pick the days of cover that fill the reserve racking to the requested level.
        def plan(items, cover):
            pallets = 0
            for it in items:
                lead = self.suppliers[it.supplier - 1]["lead"]
                days = min(cover, it.life * .4) if it.life else cover
                it.rop = math.ceil(it.daily * (lead + 6) * 1.35) + max(1, it.upc // 2)
                unit = it.upp if it.cls != "SHELVING" and not it.life else it.upc
                it.qty = max(unit, math.ceil(it.daily * days / unit) * unit)
                stock = it.rop - it.daily * (lead + 2) + it.qty / 2
                pallets += max(0, math.ceil((stock - it.hi * .6) / it.upp))
            return pallets
        for zones in (("PALLET", "SHELVING"), ("CHILLED",), ("HAZMAT",)):
            items = [i for i in self.items if i.cls in zones]
            goal = len(self.free[zones[0]]) * min(.97, cfg.fill_pct / 100 * 1.18)   # demand swings eat some of it
            low, high = 2.0, 150.0
            for _ in range(18):
                mid = (low + high) / 2
                low, high = (mid, high) if plan(items, mid) < goal else (low, mid)
            plan(items, low)

    @staticmethod
    def shop_cases(it):
        """Average cases per line on a shop order. Shops buy big things one at a time."""
        return 1.0 if it.upc * it.vol > 60000 or it.upc >= 60 else 2.0

    def slot_items(self):
        """Give each item a fixed pick location. Fast movers mostly near the dock, but not perfectly."""
        rng = self.rng
        for zone, faces in self.faces.items():
            items = [i for i in self.items if i.cls == zone]
            faces = sorted(faces, key=lambda f: self.y[f] + rng.uniform(0, self.far_end * .6))[:len(items)]
            items.sort(key=lambda i: -i.daily / i.upc * rng.uniform(.4, 1.6))
            for it, face in zip(items, faces):
                it.home = face
                self.owner[face], self.stock[face] = it, []
        for it in self.items:
            it.row.update(home_location=self.code[it.home], pick_min_qty=it.lo, pick_max_qty=it.hi, reorder_point=it.rop,
                          reorder_qty=it.qty)

    def setup_people(self):
        cfg, rng = self.cfg, self.rng
        self.workers, used = [], set()
        margin = {"lean": .92, "normal": 1.3, "generous": 1.75}[cfg.staffing]
        peak = max(1, 1 + cfg.growth_pct / 100) ** .5 * (1.12 if cfg.seasonality else 1)
        lines = self.lines_per_day * 7 / 5.5 * peak      # Sundays and half Saturdays are caught up in the week
        moves = sum(i.daily / i.upp * 2 + i.daily / max(i.hi - i.lo, 1) for i in self.items) * 7 / 5.5 * peak
        both = lambda hours, least=1: max(least, math.ceil(hours * margin / 7.2 / 2 / .94))
        counts = {"PICKER": both(lines * 58 / HOUR, 2), "REACH_DRIVER": both(moves * 150 / HOUR),
                  "RECEIVER": both(moves * .4 * 110 / HOUR), "LOADER": both(lines * 9 / HOUR),
                  "INVENTORY": both(1 + len(self.items) / 250), "SUPERVISOR": 1}
        part_time = {"PICKER": .4, "LOADER": .4, "RECEIVER": .25}
        gear = {"PICKER": "Pick cart", "REACH_DRIVER": "Reach truck", "RECEIVER": "Pallet jack", "LOADER": "Pallet jack",
                "INVENTORY": "Handheld scanner", "SUPERVISOR": "Desktop"}
        cost = {"PICKER": 24, "REACH_DRIVER": 28, "RECEIVER": 25, "LOADER": 24.5, "INVENTORY": 27, "SUPERVISOR": 38}

        def hire(role, shift, first, last=None, days=(0, 1, 2, 3, 4, 5)):
            while True:
                a, b = rng.choice(catalog.FIRST_NAMES), rng.choice(catalog.LAST_NAMES)
                login = (a[0] + b).lower()
                login = login if login not in used else f"{login}{len(self.workers)}"
                if login not in used:
                    break
            used.add(login)
            w = Worker()
            w.id, w.role, w.shift, w.first_day, w.last_day = len(self.workers) + 1, role, shift, first, last
            w.speed = min(1.45, max(.65, rng.lognormvariate(0, .16)))
            w.days = days
            hired = first if first > 0 else (last or 0) - rng.randint(20, 2000)
            if hired > -90:
                w.speed *= .85                                   # new people need time to learn
            w.row = (w.id, login, a, b, f"{login}@warehouse.example.com", role, shift, "PART_TIME" if len(days) < 5 else "FULL_TIME", gear[role],
                     round(cost[role] * rng.uniform(.95, 1.12), 2), self.day_name(hired),
                     None if last is None else self.day_name(last), int(last is None))
            self.workers.append(w)

        self.add("users", (1, "system", "System", "Account", "system@warehouse.example.com", "SYSTEM", None, None, None, None,
                           self.day_name(-3000), None, 1))
        self.workers.append(None)
        for role, count in counts.items():
            for shift in ("EARLY", "LATE"):
                capacity = count
                while capacity > .2:
                    days = tuple(range(6))
                    if count > 1 and rng.random() < part_time.get(role, 0):
                        days = tuple(sorted(rng.sample(range(5), 3)))
                    capacity -= .6 if len(days) == 3 else 1
                    if role != "SUPERVISOR" and cfg.days >= 30 and rng.random() < .1:
                        swap = rng.randint(7, cfg.days - 7)
                        hire(role, shift, 0, swap - 1, days)
                        hire(role, shift, swap, None, days)
                    else:
                        hire(role, shift, 0, None, days)
        office = [("MANAGER", 1), ("PLANNER", 2), ("CUSTOMER_SERVICE", 2 + cfg.clients // 4), ("IT_ADMIN", 1)]
        gear.update({role: "Desktop" for role, _ in office})
        cost.update(MANAGER=52, PLANNER=34, CUSTOMER_SERVICE=29, IT_ADMIN=41)
        for role, count in office:                               # they have accounts but never touch stock
            for _ in range(count):
                hire(role, None, 0)
        for _ in range(len(self.workers) // 8 + 1):              # left before the data starts
            hire(rng.choice(["PICKER", "PICKER", "LOADER", "RECEIVER"]), rng.choice(["EARLY", "LATE"]), -10 ** 6, -rng.randint(5, 300))
        self.rows["users"] += [w.row for w in self.workers if w]
        self.write("users")

    def setup_customers(self):
        cfg, rng = self.cfg, self.rng
        weights = [c[2] for c in catalog.CITIES]
        total = sum(c["orders"] for c in self.clients)
        for c in self.clients:
            c["customers"] = {}
            expected = cfg.days * c["orders"]
            for kind, count in (("B2C", min(40000, int(expected * c["b2c"] * .6) + 5)), ("B2B", max(4, int(60 * c["orders"] / total) + 4))):
                ids = []
                for _ in range(count):
                    city, country, _w = rng.choices(catalog.CITIES, weights)[0]
                    name = (f"{rng.choice(catalog.FIRST_NAMES)} {rng.choice(catalog.LAST_NAMES)}" if kind == "B2C"
                            else f"{rng.choice(catalog.SHOP_A)} {rng.choice(catalog.SHOP_B)} {city}")
                    cid = self.new_id("customers")
                    ids.append(cid)
                    self.add("customers", (cid, c["id"], name, kind, city, country))
                c["customers"][kind] = ids
        self.write("customers")
        for n, (name, service, _times, base, per_kg, _lane) in enumerate(catalog.CARRIERS, 1):
            self.add("carriers", (n, name, service, base, per_kg))
        self.queue, self.staged, self.dock_queue, self.inbound, self.back = [], [], [], [], []
        self.tables = {}

    # ------------------------------------------------------------------ stock movements
    def new_lot(self, item, day, made=None):
        if not item.life:
            return 0
        made = made if made is not None else day - self.rng.randint(0, max(1, int(item.life * .12)))
        expiry = made + item.life
        self.lots.append((f"L{len(self.lots):06d}", self.day_name(expiry), expiry))
        return len(self.lots) - 1

    def put(self, loc, lot, qty, t):
        """Add units to a racking location's live stock."""
        rows = self.stock[loc]
        if rows is None:
            rows = self.stock[loc] = []
        for row in rows:
            if row[0] == lot:
                row[1] += qty
                break
        else:
            rows.append([lot, qty])
            if lot:
                if len(rows) > 1:
                    rows.sort(key=lambda r: self.lots[r[0]][2])
                heapq.heappush(self.lot_places, (self.lots[lot][2], loc, lot))
        self.last_in[loc] = max(self.last_in[loc], t)
        self.last_any[loc] = max(self.last_any[loc], t)

    def arrive(self, loc, until):
        """Stock on its way to a pick location that has arrived by now."""
        coming = self.coming.get(loc)
        if not coming:
            return
        coming.sort(key=lambda c: c[0])
        while coming and coming[0][0] <= until:
            t, lot, qty = coming.pop(0)
            self.put(loc, lot, qty, t)
        if not coming:
            del self.coming[loc]

    def on_face(self, item):
        return sum(r[1] for r in self.stock[item.home]) + sum(c[2] for c in self.coming.get(item.home, ()))

    def free_bin(self, zone, home):
        """An empty reserve location, close to the item's pick location."""
        free = self.free["PALLET" if zone == "SHELVING" else zone]
        if not free:
            return None
        best, best_d = None, 1e9
        for _ in range(6):
            k = self.rng.randrange(len(free))
            d = abs(self.x[free[k]] - self.x[home]) + abs(self.y[free[k]] - self.y[home])
            if d < best_d:
                best, best_d = k, d
        free[best], free[-1] = free[-1], free[best]
        return free.pop()

    def store(self, item, loc, lot, qty, t):
        self.owner[loc], self.stock[loc] = item, []
        self.put(loc, lot, qty, t)
        item.reserve.append(loc)

    def release(self, loc):
        """An emptied reserve location becomes free again."""
        self.owner[loc].reserve.remove(loc)
        self.free[self.locs[loc]["zone"]].append(loc)
        self.owner[loc], self.stock[loc] = None, None

    def walk(self, w, loc):
        """Metres from where someone is to a location, walking around the racks."""
        x, y = self.x[loc], self.y[loc]
        if abs(w.x - x) < 4:
            d = abs(w.y - y)
        else:
            d = abs(w.x - x) + min(w.y + y - 2 * 10, 2 * self.far_end - w.y - y)
        w.x, w.y = x, y
        return max(d, 1)

    def take_worker(self, role, t, need=300):
        """The first person of this role who can start, or None when nobody can today."""
        crew = self.crew[role]
        while crew:
            free, _, w = heapq.heappop(crew)
            start = max(free, t)
            if not w.broke and start > w.start + 3.6 * HOUR:
                start, w.broke = start + 1800, True             # lunch break
            if start + need <= w.end:
                return w, start
            if t + need > w.end or free + need > w.end:
                continue                                         # shift is over
            return w, start
        return None, None

    def done(self, w, t):
        w.free = t
        heapq.heappush(self.crew[w.role], (t, w.id, w))

    def replenish(self, item, t, needed=0):
        """Bring a reserve pallet down to the pick location. Returns the arrival time or None."""
        if not item.reserve:
            return None
        lots, last_in, stock = self.lots, self.last_in, self.stock
        src = min(item.reserve, key=lambda r: (lots[stock[r][0][0]][2], last_in[r] > t + 1200, last_in[r], stock[r][0][1]))
        w, start = self.take_worker("REACH_DRIVER", t)
        if not w:
            return None
        lot, have = stock[src][0]
        room = max(needed, item.hi - self.on_face(item))
        qty = min(have, room if have <= room else max(item.upc, room // item.upc * item.upc))
        secs = (self.walk(w, src) / 2.2 + 45 + self.locs[src]["z_m"] * 6 + self.walk(w, item.home) / 2.2 + 25) / w.speed
        end = max(start + secs, last_in[src] + 1)
        if end > self.limit:
            self.done(w, start)
            return None
        self.tx(end, "REPLENISH", item, lot, self.code[src], self.code[item.home], qty, w.id, secs=secs)
        self.done(w, end)
        self.last_any[src] = max(self.last_any[src], end)
        stock[src][0][1] -= qty
        if not stock[src][0][1]:
            self.release(src)
        self.coming[item.home].append((end, lot, qty))
        return end

    def opening_stock(self):
        rng, t = self.rng, 5 * HOUR
        on_the_way = defaultdict(list)
        for it in self.items:
            lead, share = self.suppliers[it.supplier - 1]["lead"], rng.random()
            pipeline = min(.9, lead * it.daily / it.qty)
            total = it.rop + it.qty * share
            if share > 1 - pipeline and it.weight:               # ordered recently, still on its way
                total -= it.qty
                on_the_way[it.supplier, rng.randint(1, lead)].append([it, it.qty])
                it.on_order += it.qty
            total = max(it.upc, int(total // it.upc) * it.upc)
            if it.weight == 0:
                total = min(total, it.upp * 2)
            first = min(total, it.hi)
            made = lambda: -rng.randint(0, max(1, int(it.life * .3)))
            pieces = [(it.home, first)]
            total -= first
            while total > 0:
                loc = self.free_bin(it.cls, it.home)
                if loc is None:
                    break
                pieces.append((loc, min(total, it.upp)))
                total -= it.upp
            lots = sorted((self.new_lot(it, 0, made()) for _ in pieces), key=lambda l: self.lots[l][2]) if it.life else [0] * len(pieces)
            for (loc, qty), lot in zip(pieces, lots):
                if loc == it.home:
                    self.put(loc, lot, qty, t)
                else:
                    self.store(it, loc, lot, qty, t)
                it.on_hand += qty
                self.tx(t, "OPENING", it, lot, None, self.code[loc], qty, 1, reason="OPENING_BALANCE")
                t += 1 if rng.random() < .3 else 0

        for (supplier, due), lines in on_the_way.items():
            s = self.suppliers[supplier - 1]
            while (due + self.cfg.first_day.weekday()) % 7 >= 5:
                due += 1
            for k in range(0, len(lines), 25):
                self.inbound.append({"client": s["client"], "supplier": supplier, "created": -rng.randrange(2 * HOUR, 15 * HOUR), "due": due,
                                     "arrive": due, "at": due * DAY + int(rng.triangular(6.3, 17, 8.5) * HOUR), "lines": lines[k:k + 25]})

    # ------------------------------------------------------------------ one day
    def run_day(self, day):
        cfg = self.cfg
        date = cfg.first_day + timedelta(days=day)
        self.day, self.midnight, weekday = day, day * DAY, date.weekday()
        self.last = day == cfg.days - 1
        self.now = self.midnight + 15 * HOUR if self.last else None      # the data stops in the middle of the last afternoon
        self.limit = self.now or self.midnight + 23 * HOUR
        self.new_orders(day, date, weekday)
        if weekday != 6:
            self.staff(day, weekday)
            self.expire(day)
            self.purchase(day, weekday)
            self.work(day)
            self.ship(day)
            for loc in list(self.coming):
                self.arrive(loc, 1e18)
            self.move_and_count()
        self.snapshot(day)
        self.flush_log(self.midnight + DAY + 4 * HOUR)
        for table in ("orders", "order_lines", "shipments", "shifts", "inbound", "inbound_lines"):
            self.write(table)

    def staff(self, day, weekday):
        rng = self.rng
        self.crew, self.present = defaultdict(list), []
        for w in self.workers[1:]:
            if not w.shift or weekday not in w.days or day < w.first_day or (w.last_day is not None and day > w.last_day):
                continue
            if weekday == 5 and (w.shift == "LATE" or rng.random() < .45):
                continue
            if rng.random() < .055 and w.role != "SUPERVISOR":
                continue                                          # sick or on leave
            begin = self.midnight + (6 if w.shift == "EARLY" else 14) * HOUR + rng.randint(-420, 300)
            if self.now and begin >= self.now:
                continue
            finish = begin + 8 * HOUR + rng.randint(-120, 900)
            w.start, w.end, w.free, w.broke = begin, min(finish, self.now or finish), begin + 300, False
            w.x, w.y = 6, 8
            heapq.heappush(self.crew[w.role], (w.free, w.id, w))
            self.present.append(w)
            self.add("shifts", (self.new_id("shifts"), w.id, self.day_name(day), self.stamp(begin),
                                self.stamp(finish) if not self.now or finish <= self.now else None, 30))

    def new_orders(self, day, date, weekday):
        cfg, rng = self.cfg, self.rng
        month = date.month - 1
        growth = 1 + cfg.growth_pct / 100 * (day / max(1, cfg.days - 1))
        noise = rng.lognormvariate(0, .09)
        for c in self.clients:
            key = (c["id"], month if cfg.seasonality else 0)
            if key not in self.tables or day % 7 == 0:
                season = lambda i: catalog.SEASON.get(i.category, [1] * 12)[month] if cfg.seasonality else 1
                weights = [i.weight * season(i) if i.stop > day else 0 for i in c["items"]]
                base = sum(i.weight for i in c["items"])
                self.tables[key] = (list(accumulate(weights)), sum(weights) / base if base else 0)
            cum, level = self.tables[key]
            if not cum or cum[-1] <= 0:
                continue
            for kind, share in (("B2C", c["b2c"]), ("B2B", 1 - c["b2c"])):
                mean = c["orders"] * share * growth * noise * level * WEEKDAY[kind][weekday]
                count = max(0, round(rng.gauss(mean, math.sqrt(mean)))) if mean > 8 else sum(rng.random() < mean / 16 for _ in range(16))
                for _ in range(count):
                    self.new_order(c, kind, cum, day)

    def new_order(self, c, kind, cum, day):
        rng = self.rng
        created = self.midnight + rng.choices(range(24), HOURS[kind])[0] * HOUR + rng.randrange(HOUR)
        if self.now and created >= self.now - 60:
            return
        o = Order()
        o.client, o.type, o.created = c["id"], kind, created
        buyers = c["customers"][kind]
        o.customer = buyers[int(len(buyers) * rng.random() ** 1.4)]
        o.priority = "EXPRESS" if kind == "B2C" and rng.random() < .12 else "STANDARD"
        # Before 14:00: leaves the same working day. Later: the next one. Shops get one day more.
        due = day + (created - self.midnight >= 14 * HOUR) + (kind == "B2B")
        while (due + self.cfg.first_day.weekday()) % 7 >= 5:
            due += 1
        o.due = due * DAY + 22 * HOUR + 1800
        n = min(len(cum), rng.choices([1, 2, 3, 4, 5, 6], [52, 24, 12, 7, 3, 2])[0] if kind == "B2C"
                else max(1, min(40, round(rng.lognormvariate(1.85, .6)))))
        chosen = {}
        for it in rng.choices(c["items"], cum_weights=cum, k=n):
            if kind == "B2C":
                chosen[it] = chosen.get(it, 0) + rng.choices([1, 2, 3, 4], [84, 10, 4, 2])[0]
            else:
                chosen[it] = chosen.get(it, 0) + it.upc * (1 if self.shop_cases(it) == 1 else rng.choices([1, 2, 3, 4], [40, 32, 16, 12])[0])
        o.lines = [[it, qty, 0] for it, qty in chosen.items()]
        o.kg = sum(it.kg * q for it, q in chosen.items())
        o.carrier = 2 if o.priority == "EXPRESS" else 4 if o.kg > 60 else rng.choice([1, 1, 3])
        o.tries, o.started, o.picked, o.picker, o.status, o.shipment, o.shipped = 0, None, None, None, "NEW", None, None
        if rng.random() < .011:
            o.status = "CANCELLED"
        self.queue.append((max(created + rng.randint(60, 600), self.midnight + 6 * HOUR), created, rng.random(), o))

    def purchase(self, day, weekday):
        """Suppliers have fixed order days. Everything at or below its reorder point goes on the delivery."""
        rng = self.rng
        for s in self.suppliers:
            if weekday not in s["days"]:
                continue
            need = [it for it in s["items"] if it.stop > day and it.weight and it.on_hand + it.on_order <= it.rop * 1.15]
            for k in range(0, len(need), 25):
                lines = [[it, it.qty] for it in need[k:k + 25]]
                for it, qty in lines:
                    it.on_order += qty
                due = day + s["lead"]
                while (due + self.cfg.first_day.weekday()) % 7 >= 5:
                    due += 1
                arrive = due + (rng.randint(1, 4) if rng.random() < s["late"] else 0)
                while (arrive + self.cfg.first_day.weekday()) % 7 == 6:
                    arrive += 1
                created = self.midnight + 9 * HOUR + rng.randrange(6 * HOUR)
                self.inbound.append({"client": s["client"], "supplier": s["id"], "created": min(created, self.limit - 60), "due": due, "arrive": arrive,
                                     "at": arrive * DAY + int(rng.triangular(6.3, 17, 8.5) * HOUR), "lines": lines})

    def work(self, day):
        """Everything that happens on the floor, in the order it is asked for."""
        end_of_day = self.midnight + 22 * HOUR
        events = []
        waiting = []
        for release, created, tie, o in self.queue:
            if release >= min(end_of_day, self.limit):
                waiting.append((release, created, tie, o))
            else:
                events.append((max(release, self.midnight + 6 * HOUR), 1 if o.priority == "EXPRESS" else 2, tie, "order", o))
        self.queue = waiting
        today = [d for d in self.inbound if d["arrive"] <= day and d["at"] < self.limit]
        self.inbound = [d for d in self.inbound if not (d["arrive"] <= day and d["at"] < self.limit)]
        events += [(d["at"], 0, n, "truck", d) for n, d in enumerate(today)]
        leftovers, self.dock_queue = self.dock_queue, []
        events += [(self.midnight + 6 * HOUR + 600, 0, 1000 + n, "putaway", p) for n, p in enumerate(leftovers)]
        ready = [r for r in self.back if r[0] <= day]
        self.back = [r for r in self.back if r[0] > day]
        events += [(self.midnight + int(self.rng.uniform(8, 13) * HOUR), 0, 100000 + n, "return", r) for n, r in enumerate(ready)]
        heapq.heapify(events)
        self.events = events
        while events:
            t, _, _, kind, thing = heapq.heappop(events)
            getattr(self, "do_" + kind)(t, thing)

    def do_truck(self, t, d):
        """Unload a delivery: check every pallet in, then hand it to a driver."""
        rng, day = self.rng, self.day
        dock = rng.choice(self.docks)
        iid = self.new_id("inbound")
        head = {"id": iid, "arrived": t, "left": 0, "last": t, "d": d, "dock": dock, "open": True}
        jobs = []
        for n, (it, expected) in enumerate(d["lines"], 1):
            roll = rng.random()
            got = expected
            if roll < .03 * self.mistake:                        # a short delivery, sometimes a big one
                got = max(0, expected - it.upc * rng.randint(1, max(1, expected // it.upc // 4)))
            elif roll < .038 * self.mistake:
                got = expected + it.upc
            lot = self.new_lot(it, day)
            it.on_order -= expected
            left, received = got, 0
            while left > 0:
                qty = min(left, it.upp)
                w, start = self.take_worker("RECEIVER", t)
                if not w:
                    break
                secs = rng.uniform(55, 130) / w.speed
                end = start + secs
                if end > self.limit:
                    self.done(w, start)
                    break
                self.tx(end, "RECEIVE", it, lot, None, self.code[dock], qty, w.id, inbound=iid, secs=secs)
                self.done(w, end)
                self.floor[dock, it.id, lot] += qty
                it.on_hand += qty
                left -= qty
                received += qty
                jobs.append((end, (it, lot, qty, dock, head)))
            if left > 0 and not self.last:
                got = received                                   # refused at closing time: the truck takes it back
            self.add("inbound_lines", (self.new_id("inbound_lines"), iid, n, it.id, self.lots[lot][0], self.lots[lot][1], expected,
                                       received if received or got == 0 or not self.last else None))
        head["left"] = len(jobs)
        head["open"] = bool(self.last and jobs)
        self.heads.append(head) if hasattr(self, "heads") else setattr(self, "heads", [head])
        for n, (end, job) in enumerate(jobs):
            heapq.heappush(self.events, (end, 0, 200000 + iid * 100 + n, "putaway", job))

    def do_putaway(self, t, job):
        it, lot, qty, src, head = job
        rng = self.rng
        w, start = self.take_worker("REACH_DRIVER", t)
        if not w:
            self.dock_queue.append(job)
            return
        room = it.hi - self.on_face(it)
        parts = []
        if room >= qty and not it.reserve:
            parts = [(it.home, qty)]
        elif it.cls == "SHELVING" and not it.reserve and room >= it.upc:
            parts = [(it.home, room // it.upc * it.upc)]
        rest = qty - sum(p[1] for p in parts)
        if rest:
            loc = self.free_bin(it.cls, it.home)
            if loc is not None:
                parts.append((loc, rest))
        left = qty
        for loc, n in parts:
            secs = (self.walk(w, src) / 2.2 + 30 + self.walk(w, loc) / 2.2 + 40 + self.locs[loc]["z_m"] * 6) / w.speed * rng.uniform(.85, 1.25)
            end = max(start + secs, self.last_any[loc] + 1 if loc != it.home else 0)
            if end > self.limit:
                if loc != it.home:
                    self.free[self.locs[loc]["zone"]].append(loc)
                break
            self.tx(end, "PUTAWAY", it, lot, self.code[src], self.code[loc], n, w.id, inbound=head and head["id"], secs=secs)
            if loc == it.home:
                self.coming[loc].append((end, lot, n))
            else:
                self.store(it, loc, lot, n, end)
            left -= n
            start = end
            if head:
                head["last"] = max(head["last"], end)
        self.done(w, start)
        self.floor[src, it.id, lot] -= qty - left
        if left:
            self.dock_queue.append((it, lot, left, src, head))   # no room or no time: it waits on the dock
        elif head:
            head["left"] -= 1

    def do_return(self, t, r):
        _, order, line, it, lot, qty = r
        w, start = self.take_worker("INVENTORY", t)
        if not w or start + 200 > self.limit:
            self.back.append((self.day + 1,) + r[1:])
            if w:
                self.done(w, start)
            return
        secs = self.rng.uniform(50, 160)
        end = start + secs
        self.tx(end, "RETURN", it, lot, None, self.code[self.returns], qty, w.id, order=order, line=line, secs=secs)
        it.on_hand += qty
        if self.rng.random() < .22 or (lot and self.lots[lot][2] <= self.day + 20):
            end += 40
            self.tx(end, "ADJUST", it, lot, self.code[self.returns], None, qty, w.id, reason="DAMAGED_RETURN", secs=40)
            it.on_hand -= qty
        else:
            secs = self.walk(w, self.returns) / 1.3 + self.walk(w, it.home) / 1.3 + 25
            if end + secs > self.limit:
                self.floor[self.returns, it.id, lot] += qty
            else:
                end += secs
                self.tx(end, "PUTAWAY", it, lot, self.code[self.returns], self.code[it.home], qty, w.id, secs=secs)
                self.coming[it.home].append((end, lot, qty))
        self.done(w, end)

    def do_order(self, t, o):
        """One picker walks the whole order."""
        rng = self.rng
        if o.status == "CANCELLED":
            self.close_order(o)
            return
        retry = None
        for it, qty, _ in o.lines:                               # is everything there, or on its way?
            home = it.home
            if self.coming:
                self.arrive(home, t)
            have = sum(r[1] for r in self.stock[home])
            if have >= qty:
                continue
            coming = self.coming.get(home)
            if coming and have + sum(c[2] for c in coming) >= qty:
                ready = max(c[0] for c in coming)
            elif it.reserve:
                ready = self.replenish(it, t, qty - have)
                if ready is None:
                    ready = NO_EXPIRY * 100                      # nobody left to bring it down today
            elif o.tries < 2 and it.on_order > 0:
                ready = NO_EXPIRY * 100                          # wait for the next delivery, up to two days
            else:
                continue                                         # not coming: ship what there is
            if ready > t + 240:
                retry = max(retry or 0, ready)
        if retry:
            if retry > self.limit or retry > self.midnight + 21.5 * HOUR:
                o.tries += 1
                if o.tries <= 3:
                    self.queue.append((self.midnight + DAY + 6 * HOUR, o.created, rng.random(), o))
                    return
            else:
                heapq.heappush(self.events, (retry, 2, rng.random(), "order", o))
                return
        w, start = self.take_worker("PICKER", t, 240 + 45 * len(o.lines) if len(o.lines) < 40 else 2400)
        if not w:
            self.queue.append((self.midnight + DAY + 6 * HOUR, o.created, rng.random(), o))
            return
        self.pick(o, w, start)

    def pick(self, o, w, t):
        rng, stage = self.rng, self.stages[catalog.CARRIERS[o.carrier - 1][5] - 1]
        o.id = self.new_id("orders")
        o.lines = [[self.new_id("order_lines"), it, qty, 0, []] for it, qty, _ in o.lines]
        o.started, o.picker = None, w.id
        seq, t0, last = self.seq, t, None
        for line in sorted(o.lines, key=lambda l: seq[l[1].home]):
            lid, it, qty, _, picks = line
            home, travel, waited = it.home, self.walk(w, it.home) / 1.25, 0
            t += travel / w.speed
            while qty:
                self.arrive(home, t)
                rows = self.stock[home]
                if not rows:
                    waited += 1
                    coming = self.coming.get(home)
                    if coming:
                        ready = min(c[0] for c in coming)
                    else:
                        ready = self.replenish(it, t, qty) if waited < 6 else None
                    if ready is None or ready > min(t + 1500, self.limit - 60):
                        break
                    t = max(t, ready)
                    continue
                lot, have = rows[0]
                n = min(have, qty)
                work = (6 + 1.7 * n ** .75 * (1 + it.kg / 8) + (4 if it.row["is_fragile"] else 0)) / w.speed * rng.lognormvariate(0, .22)
                t = max(t + work, self.last_in[home] + 1)
                if t > self.limit:                               # closing time on the last day
                    t = self.limit
                    break
                self.tx(t, "PICK", it, lot, self.code[home], self.code[stage], n, w.id, order=o.id, line=lid, secs=travel / w.speed + work)
                travel, last = 0, int(t)
                o.started = o.started or last
                if have == n:
                    rows.pop(0)
                else:
                    rows[0][1] -= n
                if t > self.last_any[home]:
                    self.last_any[home] = t
                it.on_hand -= n
                qty -= n
                line[3] += n
                picks.append((lot, n))
                self.floor[stage, it.id, lot] += n
            if sum(r[1] for r in self.stock[home]) <= it.lo and home not in self.coming and it.reserve:
                self.replenish(it, t)
        t += rng.uniform(12, 30)
        self.done(w, max(t, t0 + 1))
        if o.started is None:                                    # nothing on the shelf at all
            o.status, o.picker = "CANCELLED", None
            self.close_order(o)
        else:
            o.status, o.picked = "PICKED", last
            self.staged.append(o)

    def close_order(self, o):
        """The order will not change any more: write it."""
        if len(o.lines[0]) == 3:                                 # never picked, so it has no numbers yet
            o.id = self.new_id("orders")
            o.lines = [[self.new_id("order_lines"), it, qty, 0, []] for it, qty, _ in o.lines]
        s = self.stamp
        self.add("orders", (o.id, f"SO-{100000 + o.id}", o.client, o.customer, o.type, o.priority, o.status, s(o.created), s(o.due),
                            s(o.started), s(o.picked), s(o.shipped), o.carrier, o.shipment, o.picker))
        for n, (lid, it, qty, got, _) in enumerate(o.lines, 1):
            self.add("order_lines", (lid, o.id, n, it.id, qty, got, round(it.price, 2)))

    def ship(self, day):
        rng = self.rng
        trips = []
        for cid, (_, _, times, _, _, lane) in enumerate(catalog.CARRIERS, 1):
            for clock in times:
                planned = self.midnight + int(clock[:2]) * HOUR + int(clock[3:]) * 60
                if (day + self.cfg.first_day.weekday()) % 7 == 5:
                    planned = min(planned, self.midnight + 14 * HOUR + 1800 + cid * 300)   # Saturdays close early
                late = rng.randint(-120, 900) if rng.random() < .85 else rng.randint(900, 3600)
                trips.append((planned, min(planned + late, self.midnight + 22 * HOUR + 2400), cid, lane))
        loaders = [w for w in self.present if w.role == "LOADER"]
        self.staged.sort(key=lambda o: (o.picked, o.id))
        seen = set()
        for planned, leaves, cid, lane in sorted(trips):
            if leaves > self.limit or (planned, cid) in seen:
                continue
            seen.add((planned, cid))
            load = [o for o in self.staged if o.carrier == cid and o.picked <= leaves - 600]
            if not load:
                continue
            taken = set(id(o) for o in load)
            self.staged = [o for o in self.staged if id(o) not in taken]
            here = lambda people: [w for w in people if w.start <= leaves - 1200 and w.end >= leaves - 1200]
            crew = here(loaders) or here(self.present)       # no loader around: someone else helps out
            sid, stage, kg = self.new_id("shipments"), self.stages[lane - 1], 0
            for o in load:
                w = rng.choice(crew) if crew else None
                t = rng.uniform(max(o.picked + 60, leaves - 2700, w.start + 60 if w else 0), leaves - 120)
                for lid, it, qty, got, picks in o.lines:
                    for lot, n in picks:
                        secs = rng.uniform(4, 16)
                        t = min(t + secs, leaves - 1)
                        self.tx(t, "SHIP", it, lot, self.code[stage], None, n, w.id if w else 1, order=o.id, line=lid, shipment=sid, secs=secs)
                        self.floor[stage, it.id, lot] -= n
                        kg += n * it.kg
                        if o.type == "B2C" and rng.random() < .035:
                            self.back.append((day + rng.randint(4, 16), o.id, lid, it, lot, n))
                o.status, o.shipment, o.shipped = "SHIPPED", sid, leaves
                self.close_order(o)
            self.add("shipments", (sid, cid, self.code[stage], self.stamp(planned), self.stamp(leaves), len(load), round(kg, 2)))

    def expire(self, day):
        """Food that passed its date is thrown away first thing in the morning."""
        t = self.midnight + 5.6 * HOUR
        while self.lot_places and self.lot_places[0][0] <= day:
            _, loc, lot = heapq.heappop(self.lot_places)
            row = next((r for r in self.stock[loc] or () if r[0] == lot), None)
            if not row:
                continue
            it = self.owner[loc]
            t += 15
            self.tx(t, "ADJUST", it, lot, self.code[loc], None, row[1], 1, reason="EXPIRED")
            it.on_hand -= row[1]
            self.stock[loc].remove(row)
            self.last_any[loc] = max(self.last_any[loc], t)
            if loc != it.home and not self.stock[loc]:
                self.release(loc)

    def adjust(self, t, loc, row, change, user, reason, secs=None):
        it, lot = self.owner[loc], row[0]
        here = self.code[loc]
        self.tx(t, "ADJUST", it, lot, here if change < 0 else None, here if change > 0 else None, abs(change), user, reason=reason, secs=secs)
        row[1] += change
        it.on_hand += change
        self.last_any[loc] = max(self.last_any[loc], t)
        if change > 0:
            self.last_in[loc] = max(self.last_in[loc], t)
        if not row[1]:
            self.stock[loc].remove(row)
            if loc != it.home and not self.stock[loc]:
                self.release(loc)

    def move_and_count(self):
        """Quiet jobs: tidy up pallets, report damage and count stock. Done after the day's other work per location."""
        rng = self.rng
        used = [i for i, s in enumerate(self.stock) if s]
        if not used:
            return
        for loc in rng.sample(used, min(len(used), 1 + len(used) // 700)):
            it = self.owner[loc]
            if loc == it.home or not self.free[self.locs[loc]["zone"]]:
                continue
            w, start = self.take_worker("REACH_DRIVER", self.midnight + int(rng.uniform(7, 20) * HOUR))
            if not w:
                break
            to = self.free_bin(it.cls, it.home)
            secs = (self.walk(w, loc) / 2.2 + self.walk(w, to) / 2.2 + 90) / w.speed
            end = max(start + secs, self.last_any[loc] + 1, self.last_any[to] + 1)
            if end > self.limit:
                self.free[self.locs[to]["zone"]].append(to)
                self.done(w, start)
                continue
            lot, qty = self.stock[loc][0]
            self.tx(end, "MOVE", it, lot, self.code[loc], self.code[to], qty, w.id, reason=rng.choice(["RESLOT", "CONSOLIDATE"]), secs=secs)
            self.last_any[loc] = end
            self.release(loc)
            self.store(it, to, lot, qty, end)
            self.done(w, end)
        # Every location about four times a year, fast movers more often.
        used = [i for i, s in enumerate(self.stock) if s]
        rate = 1 / 75
        for loc in used:
            it = self.owner[loc]
            fast = it.row["abc_class"] == "A" and loc == it.home
            if rng.random() > rate * (2.5 if fast else 1) or not self.stock[loc]:
                continue
            w, start = self.take_worker("INVENTORY", self.midnight + int(rng.uniform(6.2, 20) * HOUR))
            if not w:
                break
            t = max(start, self.last_any[loc] + 30)
            secs = (self.walk(w, loc) / 1.25 + rng.uniform(25, 90)) / w.speed
            if t + secs + 60 > min(self.limit, w.end + 1200):
                self.done(w, start)
                continue
            t += secs
            here = self.code[loc]
            for row in list(self.stock[loc]):
                expected, counted = row[1], row[1]
                if rng.random() < .03 * self.mistake * (1.8 if loc == it.home else .6):
                    off = max(1, int(abs(rng.gauss(0, max(1, expected * .04)))))
                    counted = max(0, expected + (off if rng.random() < .35 else -off))
                self.tx(t, "COUNT", it, row[0], here, here, 0, w.id, expected=expected, counted=counted, secs=secs)
                self.last_any[loc] = max(self.last_any[loc], t)
                if counted != expected:
                    t += 20
                    self.adjust(t, loc, row, counted - expected, w.id, "COUNT_DIFFERENCE", 20)
                elif rng.random() < .012 * self.mistake and row[1] > 1:
                    t += 25
                    self.adjust(t, loc, row, -rng.randint(1, max(1, min(row[1] - 1, it.upc))), w.id, "DAMAGED", 25)
                secs = 15
                t += secs
            self.done(w, t)

    def snapshot(self, day):
        totals = {c["id"]: [0, 0, 0.0, 0.0] for c in self.clients}
        for i, rows in enumerate(self.stock):
            if rows:
                it, qty = self.owner[i], sum(r[1] for r in rows)
                t = totals[it.client]
                t[0] += 1
                t[1] += qty
                t[2] += qty * it.vol / 1e6
                t[3] += qty * it.cost
        for client, (n, units, volume, value) in totals.items():
            self.add("daily_stock", (self.new_id("daily_stock"), self.day_name(day), client, n, units, round(volume, 2), round(value, 2)))

    # ------------------------------------------------------------------ the end
    def finish(self):
        cfg, rng, s = self.cfg, self.rng, self.stamp
        self.progress(.9, "Writing the last tables")
        self.flush_log(1e18)
        for o in self.staged:
            self.close_order(o)
        for *_, o in sorted(self.queue, key=lambda q: q[3].created):
            self.close_order(o)
        waiting = defaultdict(int)
        for it, lot, qty, src, head in self.dock_queue:
            if head:
                waiting[head["id"]] += 1
        for h in getattr(self, "heads", []):
            d, still = h["d"], waiting[h["id"]]
            self.add("inbound", (h["id"], f"ASN-{50000 + h['id']}", d["client"], d["supplier"], "RECEIVING" if still else "COMPLETED",
                                 s(d["created"]), self.day_name(d["due"]), s(h["arrived"]), None if still else s(h["last"]), self.code[h["dock"]]))
        for d in sorted(self.inbound, key=lambda d: d["at"]):
            iid = self.new_id("inbound")
            self.add("inbound", (iid, f"ASN-{50000 + iid}", d["client"], d["supplier"], "EXPECTED", s(d["created"]), self.day_name(d["due"]), None, None, None))
            for n, (it, qty) in enumerate(d["lines"], 1):
                self.add("inbound_lines", (self.new_id("inbound_lines"), iid, n, it.id, None, None, qty, None))
        # A few pallets are on hold when the data ends: stock that exists but can't be used.
        full = [i for i, st in enumerate(self.stock) if st and self.locs[i]["location_type"] == "RESERVE"]
        for loc in rng.sample(full, min(len(full), 2 + len(full) // 250)):
            self.locs[loc].update(is_blocked=1, block_reason="QUALITY_HOLD")
        self.dicts("aisles", self.aisles)
        self.dicts("locations", self.locs)
        self.dicts("items", [i.row for i in self.items])
        inv = [(self.code[loc], self.owner[loc].id, lot, qty, self.last_any[loc]) for loc, rows in enumerate(self.stock) for lot, qty in rows or ()]
        inv += [(self.code[loc], item, lot, qty, None) for (loc, item, lot), qty in sorted(self.floor.items()) if qty]
        for n, (code, item, lot, qty, t) in enumerate(inv, 1):
            self.add("inventory", (n, code, item, self.lots[lot][0], self.lots[lot][1], qty, s(t)))
        for table in list(self.rows):
            self.write(table)
        if cfg.messy:
            self.make_a_mess()
        self.con.execute("COMMIT")
        self.progress(.94, "Adding indexes")
        self.con.execute("BEGIN")
        for table in schema.TABLES:
            for sql in schema.index_sql(table):
                self.con.execute(sql)
        self.con.execute("""UPDATE inventory SET last_movement_at = (SELECT MAX(transaction_at) FROM transactions t
                            WHERE t.to_location = inventory.location_code AND t.item_id = inventory.item_id) WHERE last_movement_at IS NULL""")
        for name in schema.VIEWS:
            self.con.execute(schema.view_sql(name))
        info = {"name": cfg.name, "generator": f"Data factory {VERSION}", "settings": json.dumps(cfg.to_dict()),
                "first_day": self.day_name(0), "last_moment": self.stamp(self.now), "created_at": datetime.now().isoformat(" ", "seconds")}
        for t in schema.TABLES:
            if t.name != "dataset_info":
                info[f"rows.{t.name}"] = str(self.con.execute(f"SELECT COUNT(*) FROM {t.name}").fetchone()[0])
        self.con.executemany(schema.BY_NAME["dataset_info"].insert_sql(), info.items())
        self.con.execute("COMMIT")
        self.con.execute("ANALYZE")
        self.progress(1, "Done")

    def make_a_mess(self):
        """Typical data-entry problems in the master data. Stock and transactions stay correct."""
        rng, con = self.rng, self.con
        ids = [i.id for i in self.items]
        some = lambda share, least=2: rng.sample(ids, min(len(ids), max(least, int(len(ids) * share))))
        for i in some(.03):
            con.execute("UPDATE items SET weight_kg = NULL WHERE item_id = ?", (i,))
        for i in some(.02):                                      # typed in millimetres
            con.execute("UPDATE items SET length_cm = length_cm * 10, width_cm = width_cm * 10, height_cm = height_cm * 10 WHERE item_id = ?", (i,))
        for i in some(.02):                                      # grams instead of kilos
            con.execute("UPDATE items SET weight_kg = weight_kg * 1000 WHERE item_id = ?", (i,))
        for i in some(.03):
            con.execute("UPDATE items SET barcode = NULL WHERE item_id = ?", (i,))
        for i in some(.04):
            con.execute("UPDATE items SET sku_name = '  ' || UPPER(sku_name) || ' ' WHERE item_id = ?", (i,))
        for i in some(.03):
            con.execute("UPDATE items SET category = LOWER(category) WHERE item_id = ?", (i,))
        for i in some(.02):
            con.execute("UPDATE items SET is_fragile = 1 - is_fragile WHERE item_id = ?", (i,))
        names = {"BE": "Belgium", "NL": "netherlands", "DE": "Germany", "FR": "FRANCE"}
        last = self.ids["customers"]
        for c in rng.sample(range(1, last + 1), max(3, last // 25)):
            code = con.execute("SELECT country FROM customers WHERE customer_id = ?", (c,)).fetchone()[0]
            con.execute("UPDATE customers SET country = ? WHERE customer_id = ?", (names.get(code, code.lower()), c))


def generate(cfg, path, progress=None):
    """Make a dataset. Writes next to the target first, so a half-finished file never looks complete."""
    path = str(path)
    part = path + ".part"
    try:
        Simulation(cfg, part, progress).run()
        os.replace(part, path)
    finally:
        if os.path.exists(part):
            os.remove(part)
    return path
