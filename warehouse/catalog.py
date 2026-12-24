"""Made-up companies, people and products. Edit freely: this file is only lists.

Nobody and nothing here is real. Emails use example.com and barcodes use the
in-store EAN range, so they can never match a real person or product.
"""

# code, name, industry, city, country, categories, share of orders, share of B2C
CLIENTS = [
    ("CSM", "Casa Morrow", "Home and kitchen", "Antwerp", "BE", ["Kitchen", "Home"], 18, .85),
    ("OAK", "Oat and Anchor Foods", "Food and drinks", "Rotterdam", "NL", ["Grocery", "Chilled food"], 15, .35),
    ("VDL", "Verdel Cleaning", "Cleaning products", "Lille", "FR", ["Cleaning", "Home"], 10, .55),
    ("LMN", "Luma Nord Electronics", "Consumer electronics", "Eindhoven", "NL", ["Electronics"], 17, .92),
    ("HLD", "Halden Fresh", "Chilled food", "Ghent", "BE", ["Chilled food", "Grocery"], 7, .15),
    ("TND", "Tindra Toys", "Toys and games", "Aarhus", "DK", ["Toys"], 10, .80),
    ("PTW", "Petalwise Beauty", "Personal care", "Lyon", "FR", ["Beauty"], 12, .90),
    ("BRF", "Brightforge Tools", "Tools and hardware", "Dortmund", "DE", ["Tools", "Paint"], 9, .50),
    ("FJL", "Fjellmark Outdoor", "Sports and outdoor", "Bergen", "NO", ["Sports"], 9, .85),
    ("MSW", "Mosswick Pets", "Pet supplies", "Utrecht", "NL", ["Pets"], 8, .80),
    ("PLQ", "Papier Lindqvist", "Office supplies", "Malmo", "SE", ["Office"], 7, .45),
    ("STH", "Stitch Harbour", "Clothing", "Porto", "PT", ["Clothing"], 11, .93),
]

COLOURS = ["black", "white", "grey", "navy", "forest green", "sand", "red", "sky blue"]
SCENTS = ["lavender", "citrus", "unscented", "green tea", "sea salt", "rose"]
FLAVOURS = ["original", "sea salt", "honey", "smoked paprika", "vanilla", "berry", "dark chocolate", "lemon"]
SIZES = ["XS", "S", "M", "L", "XL"]
EDITIONS = ("Eco", "Pro", "Basic", "Plus", "Classic", "Trade", "Series 2")
FOOD_EDITIONS = ("organic", "value", "premium", "limited edition", "export")
LENGTHS = ["1 m", "2 m", "3 m", "5 m"]
PACKS = ["single", "2-pack", "4-pack"]
FINISH = ["matt", "satin", "gloss"]

# name, length, width, height (cm), weight (kg), cost (EUR), units per case, variants, description, flags
# flags: F fragile, C chilled, L lot and expiry tracked, or a hazard class such as "3"
PRODUCTS = {
    "Kitchen": [
        ("Stoneware mug 350 ml", 12, 9, 10, .38, 2.4, 24, COLOURS, "Glazed stoneware, dishwasher safe", "F"),
        ("Wine glass set of 6", 27, 18, 23, 1.2, 8.5, 6, ["classic", "tall", "stemless"], "Clear soda-lime glass in a divider box", "F"),
        ("Cast iron pan", 45, 27, 6, 2.6, 14.0, 4, ["20 cm", "24 cm", "28 cm"], "Pre-seasoned, suits every hob", ""),
        ("Chef knife 20 cm", 36, 8, 3, .28, 9.8, 12, ["walnut handle", "black handle"], "High-carbon steel with blade guard", ""),
        ("Chopping board", 38, 26, 2, .95, 6.2, 10, ["oak", "bamboo", "acacia"], "Oiled hardwood with juice groove", ""),
        ("Food storage box 1.2 L", 20, 14, 9, .21, 1.7, 24, COLOURS[:5], "Leakproof lid, freezer and microwave safe", ""),
        ("Electric kettle 1.7 L", 24, 18, 25, 1.25, 15.5, 6, COLOURS[:4], "2200 W with boil-dry protection", ""),
        ("Dinner plate set of 4", 28, 28, 11, 2.9, 11.0, 4, COLOURS[:5], "Porcelain, stackable", "F"),
        ("Silicone spatula", 30, 6, 2, .07, .9, 60, COLOURS, "Heat resistant to 230 C", ""),
        ("Stand mixer 5 L", 42, 28, 36, 7.8, 96.0, 1, COLOURS[:5], "1000 W with three attachments", ""),
    ],
    "Home": [
        ("Cotton bath towel", 36, 26, 7, .55, 4.6, 20, COLOURS, "500 g/m2 combed cotton", ""),
        ("Scented candle", 9, 9, 11, .42, 2.9, 24, SCENTS, "Soy wax in glass, 40 hours", "F"),
        ("Folding side table", 62, 45, 8, 4.3, 17.5, 2, ["oak", "white", "black"], "Folds flat, holds 30 kg", ""),
        ("Laundry basket 45 L", 58, 38, 28, 1.1, 5.4, 6, COLOURS[:5], "Ventilated, stackable", ""),
        ("LED desk lamp", 40, 18, 12, .92, 12.8, 8, COLOURS[:4], "Three light colours, USB port", "F"),
        ("Duvet 200 x 200", 62, 45, 24, 2.4, 21.0, 4, ["summer", "all season", "winter"], "Hollow fibre filling, machine washable", ""),
        ("Picture frame", 33, 25, 3, .60, 3.1, 18, ["A4 oak", "A4 black", "A3 oak", "A3 black"], "Real glass front, hangs both ways", "F"),
        ("Bookcase 5 shelves", 184, 32, 12, 23.5, 38.0, 1, ["oak", "white", "black"], "Flat packed, fittings included", ""),
        ("Wall hook set of 5", 14, 9, 3, .16, 1.6, 48, COLOURS[:4], "Screws and plugs included", ""),
    ],
    "Grocery": [
        ("Rolled oats 1 kg", 22, 14, 7, 1.02, .85, 10, ["original", "jumbo", "gluten free"], "Whole grain oats in a paper bag", "L365"),
        ("Olive oil 750 ml", 8, 8, 29, 1.25, 4.9, 6, ["extra virgin", "mild", "lemon"], "Cold pressed, dark glass bottle", "FL540"),
        ("Pasta 500 g", 24, 9, 5, .51, .55, 24, ["penne", "fusilli", "spaghetti", "farfalle"], "Durum wheat, bronze cut", "L730"),
        ("Tomato passata 690 g", 8, 8, 18, 1.0, .95, 12, ["plain", "basil", "garlic"], "Sieved tomatoes in a glass bottle", "FL600"),
        ("Crisps 150 g", 28, 20, 7, .17, .75, 14, FLAVOURS[:4], "Kettle cooked potato crisps", "L150"),
        ("Ground coffee 250 g", 16, 8, 6, .26, 2.6, 16, ["mild", "medium", "dark", "decaf"], "100% arabica, vacuum packed", "L400"),
        ("Granola 450 g", 25, 17, 8, .48, 1.9, 12, ["honey", "vanilla", "berry", "dark chocolate"], "Oven baked clusters", "L270"),
        ("Sparkling water 6 x 1.5 L", 29, 20, 33, 9.3, 1.4, 1, ["plain", "lemon", "mint"], "Shrink wrapped tray", "L365"),
        ("Dark chocolate 100 g", 17, 8, 1, .11, .98, 40, ["sea salt", "honey", "vanilla", "berry", "lemon"], "70% cocoa", "L365"),
        ("Orange juice 1 L carton", 7, 7, 20, 1.06, .92, 12, ["smooth", "with pulp"], "Long life, not from concentrate", "L240"),
    ],
    "Chilled food": [
        ("Greek yoghurt 500 g", 10, 10, 9, .54, 1.1, 12, ["plain", "honey", "berry", "vanilla"], "Strained yoghurt, keep at 2-6 C", "CL35"),
        ("Aged cheese 400 g", 16, 9, 4, .42, 3.4, 16, ["gouda", "cheddar", "comte style"], "Vacuum packed wedge, keep at 2-6 C", "CL120"),
        ("Butter 250 g", 11, 7, 4, .26, 1.6, 40, ["salted", "unsalted"], "82% fat, keep at 2-6 C", "CL90"),
        ("Fresh pesto 190 g", 7, 7, 9, .30, 1.7, 12, ["basil", "red pepper", "kale"], "Glass jar, keep at 2-6 C", "FCL60"),
        ("Hummus 200 g", 11, 11, 5, .22, .95, 18, ["original", "smoked paprika", "beetroot"], "Keep at 2-6 C", "CL40"),
        ("Oat drink 1 L fresh", 7, 7, 23, 1.05, .98, 12, ["original", "barista", "vanilla"], "Keep at 2-6 C", "CL60"),
        ("Smoked salmon 150 g", 23, 14, 2, .17, 4.2, 20, ["classic", "dill"], "Sliced, keep at 0-4 C", "CL30"),
        ("Fresh ravioli 300 g", 21, 16, 4, .32, 1.9, 12, ["ricotta", "mushroom", "pumpkin"], "Keep at 2-6 C", "CL45"),
    ],
    "Cleaning": [
        ("All-purpose cleaner 1 L", 9, 7, 27, 1.08, 1.2, 12, SCENTS, "Spray bottle, for all hard floors and tops", ""),
        ("Dishwasher tablets 60", 24, 17, 9, 1.15, 5.2, 8, ["classic", "all in one"], "Soluble wrapper", ""),
        ("Microfibre cloths 10-pack", 22, 16, 5, .30, 2.3, 30, ["mixed", "grey", "blue"], "Lint free, washable at 60 C", ""),
        ("Laundry liquid 3 L", 27, 13, 28, 3.2, 5.9, 4, SCENTS[:4], "60 washes, colour care", ""),
        ("Drain cleaner 1 L", 9, 9, 24, 1.35, 2.2, 12, ["gel", "liquid"], "Contains sodium hydroxide", "8"),
        ("Bleach 2 L", 14, 9, 29, 2.2, .9, 6, ["original", "pine"], "Contains sodium hypochlorite", "8"),
        ("Methylated spirits 1 L", 9, 9, 23, .92, 1.9, 12, ["85%", "95%"], "Highly flammable liquid", "3"),
        ("Air freshener aerosol 300 ml", 6, 6, 20, .32, 1.1, 24, SCENTS, "Pressurised container", "2.1"),
        ("Mop and bucket set", 48, 30, 28, 1.9, 8.7, 4, ["grey", "blue"], "Foot-pedal wringer", ""),
    ],
    "Electronics": [
        ("USB-C cable", 14, 9, 2, .05, 1.8, 100, LENGTHS, "Braided, 100 W charging", ""),
        ("Wireless earbuds", 11, 9, 4, .16, 17.5, 40, COLOURS[:5], "Noise cancelling, 24 hours with case", ""),
        ("Phone case", 19, 11, 2, .06, 1.9, 80, COLOURS, "Shock-absorbing edge", ""),
        ("Power bank 20000 mAh", 16, 8, 3, .41, 13.2, 30, COLOURS[:3], "Lithium battery, two USB ports", "9"),
        ("Bluetooth speaker", 22, 12, 12, .88, 19.8, 12, COLOURS[:6], "IP67, 12 hours of play", "F"),
        ("27 inch monitor", 70, 46, 17, 6.4, 124.0, 1, ["QHD", "4K"], "IPS panel, height adjustable", "F"),
        ("Mechanical keyboard", 46, 18, 5, 1.05, 34.0, 10, ["QWERTY", "AZERTY", "QWERTZ"], "Hot-swappable switches", ""),
        ("Wireless mouse", 15, 10, 6, .17, 8.4, 40, COLOURS[:4], "Silent click, 1600 dpi", ""),
        ("Smart plug", 10, 8, 8, .14, 5.6, 48, PACKS, "Works over Wi-Fi, energy meter", ""),
        ("Webcam 1080p", 14, 10, 9, .24, 18.9, 24, ["standard", "wide angle"], "Built-in microphone, privacy cover", "F"),
        ("Soundbar", 96, 15, 13, 3.6, 71.0, 2, ["2.0", "2.1"], "120 W, HDMI and optical", "F"),
        ("HDMI cable", 16, 12, 3, .10, 2.4, 80, LENGTHS, "Ultra high speed, 48 Gbps", ""),
    ],
    "Toys": [
        ("Wooden train set", 42, 31, 9, 1.9, 13.5, 6, ["40 pieces", "80 pieces"], "Beech wood, water-based paint", ""),
        ("Building blocks tub", 34, 25, 25, 1.7, 9.8, 6, ["bright", "pastel"], "120 blocks, from 18 months", ""),
        ("Plush animal", 28, 20, 16, .26, 4.1, 20, ["bear", "fox", "rabbit", "seal", "owl"], "Recycled filling, washable", ""),
        ("Jigsaw 1000 pieces", 37, 27, 6, .78, 4.4, 12, ["harbour", "mountains", "night market", "map"], "Linen finish, poster included", ""),
        ("Card game", 13, 10, 3, .19, 2.7, 36, ["family", "travel", "party"], "2 to 6 players, 20 minutes", ""),
        ("Ride-on scooter", 60, 30, 17, 3.2, 19.9, 2, COLOURS[4:], "Folding stem, holds 50 kg", ""),
        ("Modelling clay 12 colours", 21, 16, 4, .52, 2.2, 24, ["classic", "glitter"], "Stays soft in air", ""),
        ("Doll house", 72, 41, 14, 8.8, 41.0, 1, ["townhouse", "farmhouse"], "Flat packed, 18 furniture pieces", ""),
        ("Bath toy set", 20, 16, 10, .23, 3.0, 24, ["sea animals", "boats"], "Mould-free, no hole", ""),
    ],
    "Beauty": [
        ("Face cream 50 ml", 7, 7, 6, .15, 4.6, 48, ["day", "night", "sensitive"], "Glass jar, dermatologically tested", "FL900"),
        ("Shampoo 400 ml", 7, 5, 21, .45, 2.0, 24, SCENTS, "Sulphate free", ""),
        ("Bar soap 100 g", 9, 6, 3, .11, .7, 72, SCENTS, "Cold processed, paper wrap", ""),
        ("Lipstick", 8, 3, 3, .03, 2.8, 96, ["ruby", "nude", "plum", "coral", "brick"], "Satin finish", "L1000"),
        ("Nail polish 12 ml", 8, 3, 3, .05, 1.3, 96, ["ruby", "nude", "plum", "clear"], "Flammable, quick dry", "3"),
        ("Hair dryer", 27, 22, 10, .82, 16.9, 10, COLOURS[:3], "2000 W ionic, two nozzles", ""),
        ("Perfume 50 ml", 12, 7, 5, .28, 14.5, 36, SCENTS[:4], "Flammable, glass bottle", "F3"),
        ("Bamboo toothbrush", 20, 3, 2, .02, .6, 144, ["soft", "medium", "child"], "Compostable handle", ""),
        ("Sun cream SPF 50 200 ml", 8, 5, 18, .24, 4.2, 24, ["adult", "child", "sport"], "Water resistant", "L720"),
    ],
    "Tools": [
        ("Cordless drill 18 V", 34, 28, 11, 2.3, 54.0, 4, ["body only", "with 2 batteries"], "Brushless, 60 Nm", ""),
        ("Claw hammer", 33, 13, 4, .72, 6.1, 12, ["450 g", "560 g"], "Fibreglass handle", ""),
        ("Screwdriver set", 29, 19, 5, .88, 8.9, 12, ["6 pieces", "12 pieces"], "Magnetic tips, storage rack", ""),
        ("Wood screws box of 200", 12, 9, 6, .74, 3.3, 24, ["4 x 30", "4 x 40", "5 x 50", "5 x 70"], "Zinc plated, Torx head", ""),
        ("Tape measure", 9, 9, 5, .29, 3.7, 36, ["3 m", "5 m", "8 m"], "Self-locking, magnetic hook", ""),
        ("Work gloves", 25, 13, 2, .10, 1.7, 60, SIZES[1:], "Nitrile coated, cut level C", ""),
        ("Step ladder", 148, 47, 13, 6.9, 27.0, 1, ["3 steps", "5 steps"], "Aluminium, holds 150 kg", ""),
        ("Tool box 20 inch", 51, 26, 25, 2.2, 13.8, 3, ["black", "red"], "Metal clasps, removable tray", ""),
        ("Safety glasses", 17, 7, 6, .06, 1.5, 80, ["clear", "tinted"], "Anti-fog", ""),
        ("Bench vice 100 mm", 31, 19, 17, 8.4, 31.0, 1, ["fixed", "swivel"], "Cast iron", ""),
    ],
    "Paint": [
        ("Wall paint 5 L", 23, 23, 25, 7.3, 13.9, 2, ["white", "off white", "light grey", "sage"], "Water based, 45 m2 per tin", ""),
        ("Solvent varnish 750 ml", 11, 11, 13, .89, 7.7, 6, FINISH, "Flammable, for indoor wood", "3"),
        ("Spray paint 400 ml", 7, 7, 21, .39, 2.7, 12, COLOURS, "Pressurised container", "2.1"),
        ("Paint thinner 1 L", 10, 10, 20, .90, 3.0, 12, ["synthetic", "white spirit"], "Highly flammable liquid", "3"),
        ("Paint roller set", 34, 26, 8, .48, 3.6, 16, ["18 cm", "25 cm"], "Tray, frame and two sleeves", ""),
    ],
    "Sports": [
        ("Yoga mat 6 mm", 62, 13, 13, 1.1, 8.6, 10, COLOURS, "Non-slip, carry strap", ""),
        ("Water bottle 750 ml", 27, 8, 8, .31, 4.9, 24, COLOURS, "Insulated steel, leakproof", ""),
        ("Hiking backpack 30 L", 52, 31, 12, .98, 24.5, 8, COLOURS[:5], "Rain cover and hip belt", ""),
        ("Two-person tent", 48, 17, 17, 2.9, 44.0, 4, ["green", "sand"], "3000 mm water column", ""),
        ("Dumbbell pair", 26, 21, 16, 10.2, 15.7, 1, ["2 x 5 kg", "2 x 5 kg hex"], "Rubber coated", ""),
        ("Resistance bands", 20, 15, 4, .34, 3.4, 40, ["light", "medium", "set of 5"], "Natural latex", ""),
        ("Running belt", 24, 11, 2, .09, 3.8, 60, COLOURS[:3], "Fits a phone and keys", ""),
        ("Camping stove", 21, 14, 12, .66, 14.2, 10, ["single", "double"], "Cartridge not included", ""),
        ("Folding camp chair", 92, 18, 18, 3.4, 13.3, 4, COLOURS[:5], "Holds 120 kg, carry bag", ""),
        ("Head torch 400 lm", 12, 9, 6, .13, 8.0, 40, ["battery", "rechargeable"], "Red light mode, IPX4", ""),
    ],
    "Pets": [
        ("Dry dog food 12 kg", 72, 41, 14, 12.2, 19.5, 1, ["chicken", "lamb", "salmon"], "Complete food for adult dogs", "L450"),
        ("Cat food pouches 12 x 85 g", 23, 15, 11, 1.12, 3.9, 8, ["fish", "poultry", "mixed"], "Complete food in gravy", "L600"),
        ("Clumping cat litter 10 L", 38, 27, 13, 8.6, 5.7, 1, ["unscented", "fresh"], "Low dust clay", ""),
        ("Dog lead", 22, 12, 4, .21, 4.3, 40, COLOURS[:6], "Reflective stitching, 1.8 m", ""),
        ("Pet bed", 64, 50, 19, 1.45, 14.8, 4, ["small grey", "medium grey", "medium sand"], "Removable cover", ""),
        ("Chew toy", 18, 9, 6, .19, 2.2, 48, ["bone", "ring", "rope"], "Natural rubber", ""),
        ("Ceramic pet bowl", 19, 19, 8, .74, 3.7, 12, COLOURS[:4], "Non-slip base", "F"),
        ("Aquarium 60 L", 64, 34, 40, 11.8, 47.0, 1, ["black", "white"], "Glass tank with LED hood", "F"),
        ("Bird seed 2.5 kg", 34, 20, 8, 2.52, 3.0, 6, ["wild birds", "budgie"], "Seed mix, resealable", "L365"),
    ],
    "Office": [
        ("Copy paper A4 5 x 500", 32, 23, 27, 12.6, 14.2, 1, ["80 g", "90 g", "recycled"], "Five reams per box", ""),
        ("Notebook A5", 21, 15, 2, .29, 1.9, 40, COLOURS[:6], "192 pages, dotted", ""),
        ("Ballpoint pens box of 50", 16, 12, 5, .43, 4.8, 24, ["blue", "black", "red"], "Medium point", ""),
        ("Lever arch file", 32, 29, 8, .53, 1.4, 20, COLOURS, "A4, 75 mm spine", ""),
        ("Stapler", 17, 9, 6, .34, 3.9, 24, COLOURS[:3], "Up to 25 sheets", ""),
        ("Desk organiser", 25, 17, 13, .61, 5.3, 12, ["mesh black", "bamboo"], "Five compartments", ""),
        ("Office chair", 68, 63, 34, 14.9, 72.0, 1, ["black", "grey"], "Mesh back, adjustable arms", ""),
        ("Whiteboard 90 x 60", 95, 65, 4, 4.6, 17.9, 2, ["magnetic", "standard"], "Aluminium frame, pen tray", "F"),
        ("Sticky notes 12 pads", 16, 12, 8, .55, 2.9, 24, ["yellow", "pastel", "neon"], "76 x 76 mm", ""),
        ("Shipping labels roll", 11, 11, 11, .48, 4.0, 24, ["100 x 150", "100 x 50"], "Thermal, 250 per roll", ""),
    ],
    "Clothing": [
        ("Organic T-shirt", 28, 22, 2, .18, 3.9, 40, [f"{c} {s}" for c in COLOURS[:4] for s in SIZES], "180 g/m2 jersey", ""),
        ("Hooded sweatshirt", 36, 29, 6, .62, 12.4, 16, [f"{c} {s}" for c in COLOURS[:3] for s in SIZES], "Brushed inside", ""),
        ("Straight jeans", 37, 28, 5, .71, 14.9, 16, [f"W{w}" for w in range(28, 41, 2)], "Rigid denim, five pockets", ""),
        ("Wool socks 3 pairs", 24, 12, 5, .19, 4.4, 40, ["36-38", "39-42", "43-46"], "Merino blend", ""),
        ("Rain jacket", 33, 26, 6, .49, 23.0, 12, [f"{c} {s}" for c in ["navy", "sand"] for s in SIZES], "Taped seams, packs into its pocket", ""),
        ("Canvas sneakers", 32, 20, 12, .88, 15.2, 10, [f"white {n}" for n in range(37, 46)], "Rubber sole, boxed", ""),
        ("Leather belt", 13, 13, 5, .22, 7.1, 40, ["85 cm", "95 cm", "105 cm"], "Full grain leather", ""),
    ],
}

HAZARDS = {"2.1": "2.1 Flammable gas", "3": "3 Flammable liquid", "8": "8 Corrosive", "9": "9 Lithium battery"}
# Lithium batteries travel as class 9 but may be stored in normal shelving.
STORE_WITH_HAZMAT = {"2.1", "3", "8"}

# Demand per month (January first). 1.0 is a normal month.
SEASON = {
    "Toys": [.7, .7, .8, .8, .9, .9, .9, .9, 1.0, 1.2, 1.7, 1.9],
    "Electronics": [.9, .8, .9, .9, .9, .9, .9, 1.0, 1.0, 1.1, 1.7, 1.5],
    "Sports": [1.1, .8, 1.0, 1.2, 1.3, 1.4, 1.3, 1.1, .9, .7, .8, .9],
    "Paint": [.7, .8, 1.1, 1.4, 1.5, 1.3, 1.2, 1.1, 1.0, .8, .6, .5],
    "Office": [1.2, 1.0, 1.0, .9, .9, .9, .7, 1.3, 1.5, 1.0, .9, .7],
    "Beauty": [.9, 1.0, .9, .9, 1.1, 1.1, 1.0, .9, .9, 1.0, 1.3, 1.5],
    "Kitchen": [.9, .9, .9, .9, .9, .9, .9, .9, 1.0, 1.1, 1.4, 1.5],
    "Home": [1.1, .9, .9, 1.0, 1.0, .9, .9, .9, 1.0, 1.1, 1.3, 1.2],
    "Clothing": [1.1, .8, 1.0, 1.1, 1.0, .9, .9, .9, 1.1, 1.1, 1.3, 1.2],
}

SUPPLIER_A = ["North", "Delta", "Baltic", "Royal", "Alpine", "Union", "Coastal", "Golden", "Silver", "Meridian",
              "Harbour", "Summit", "Evergreen", "Orchard", "Atlas", "Beacon"]
SUPPLIER_B = ["Trading", "Manufacturing", "Goods", "Imports", "Industries", "Works", "Supply", "Wholesale"]
SUPPLIER_COUNTRIES = [("NL", 4), ("BE", 3), ("DE", 5), ("FR", 7), ("PL", 8), ("IT", 9), ("ES", 11), ("PT", 12), ("TR", 18), ("CN", 25)]

CARRIERS = [  # name, service, departure times, base cost, cost per kg, staging lane
    ("Parcelwing", "PARCEL", ["13:00", "21:40"], 4.10, .18, 1),
    ("Quickfold Express", "EXPRESS", ["12:00", "17:00", "21:50"], 8.90, .35, 2),
    ("Bluebarrow Post", "PARCEL", ["14:30", "21:30"], 3.75, .22, 3),
    ("Ironroute Freight", "FREIGHT", ["11:00", "21:45"], 32.00, .07, 4),
]

CITIES = [("Antwerp", "BE", 7), ("Brussels", "BE", 9), ("Ghent", "BE", 5), ("Liege", "BE", 3), ("Bruges", "BE", 2),
          ("Amsterdam", "NL", 9), ("Rotterdam", "NL", 7), ("Utrecht", "NL", 4), ("Eindhoven", "NL", 3), ("Groningen", "NL", 2),
          ("Cologne", "DE", 5), ("Hamburg", "DE", 5), ("Berlin", "DE", 6), ("Munich", "DE", 4), ("Lille", "FR", 4),
          ("Paris", "FR", 8), ("Lyon", "FR", 3), ("Luxembourg", "LU", 2), ("Copenhagen", "DK", 2), ("Vienna", "AT", 2)]

FIRST_NAMES = """Adam Aisha Alina Amir Anna Anton Beata Ben Bruno Camille Carla Daan Dalia Daniel Elena Elias Emma Erik
Fatima Femke Filip Greta Hanna Hugo Ibrahim Ines Isla Ivan Jana Jonas Julia Kamil Karim Katya Lars Lea Leo Lina Lotte
Lucas Magda Marco Maria Mateusz Mehmet Mila Mina Nadia Nina Noah Nora Olga Omar Pavel Petra Pieter Rania Rosa Ruben
Samir Sara Sofia Stefan Sven Tariq Tess Thomas Tomas Vera Viktor Yara Yusuf Zoe""".split()
LAST_NAMES = """Aalbers Adler Arslan Bakker Baran Berger Blom Bosman Brandt Castel Claes Costa Demir Dubois Duval
Fischer Fontaine Garnier Haddad Hansen Horvat Ivanov Jansen Kaplan Keller Kowal Kovacs Lambert Larsen Lemaire Lindholm
Maes Marin Martens Mertens Moreau Nagy Novak Nowak Okafor Oliveira Peeters Petrov Popescu Ricci Rossi Rousseau Sahin
Santos Schmitt Silva Smit Sokol Stolz Szabo Tanaka Toth Verbeek Vermeer Visser Vogel Weber Willems Wolff Yilmaz Zeman""".split()
SHOP_A = ["Corner", "Market", "Station", "Harbour", "Old Town", "Park", "Mill", "Bridge", "Garden", "Central", "River", "Lantern"]
SHOP_B = ["Store", "Shop", "Depot", "Outlet", "Trading Post", "House"]

BLOCK_REASONS = ["DAMAGED_UPRIGHT", "MISSING_BEAM", "SPRINKLER_REPAIR", "LABEL_MISSING", "FLOOR_REPAIR"]
