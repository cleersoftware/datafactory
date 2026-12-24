"""String helpers, for Python and (as filters) for templates.

    plural("city")          "cities"         singular("people")      "person"
    plural("Child")         "Children"       possessive("James")     "James'"
    proper("first_name")    "First Name"     normalize("Hello, World!")  "hello_world"
    to_snake("OrderItem")   "order_item"     to_camel("order_item")  "OrderItem"
    wordcount("one two")    2        initials("Anna Kovács")  "AK"
    sentence(["a", "b", "c"])  "a, b and c"
    mask_email("anna@example.com")  "a***@example.com"
    random_words()          "brave-otter"    random_words(3, number=True)  "calm-amber-heron-42"
    random_code()           "K7QX2M"         (no 0/O, 1/I/L: easy to read out loud)
"""
import re
import secrets

IRREGULAR = {
    "child": "children", "person": "people", "man": "men", "woman": "women", "mouse": "mice",
    "goose": "geese", "tooth": "teeth", "foot": "feet", "ox": "oxen", "louse": "lice",
    "sheep": "sheep", "deer": "deer", "fish": "fish", "series": "series", "species": "species", "news": "news",
    "knife": "knives", "wife": "wives", "life": "lives", "leaf": "leaves", "wolf": "wolves", "calf": "calves",
    "half": "halves", "loaf": "loaves", "thief": "thieves", "shelf": "shelves", "self": "selves", "elf": "elves",
    "hero": "heroes", "potato": "potatoes", "tomato": "tomatoes", "echo": "echoes", "torpedo": "torpedoes",
    "veto": "vetoes", "photo": "photos", "piano": "pianos", "halo": "halos", "memo": "memos", "logo": "logos",
    "video": "videos", "studio": "studios", "bus": "buses", "gas": "gases", "status": "statuses",
    "quiz": "quizzes", "datum": "data", "index": "indices", "matrix": "matrices", "analysis": "analyses",
    "criterion": "criteria",
}
SINGULAR = {v: k for k, v in IRREGULAR.items()}


def _same_case(original, word):
    if original.isupper() and len(original) > 1:
        return word.upper()
    if original[:1].isupper():
        return word[:1].upper() + word[1:]
    return word


def plural(word):
    """city -> cities, box -> boxes, child -> children. Keeps the capitalisation."""
    if not word:
        return word or ""
    lower = word.lower()
    if lower in IRREGULAR:
        return _same_case(word, IRREGULAR[lower])
    if lower in SINGULAR:
        return word
    if lower.endswith("y") and len(lower) > 1 and lower[-2] not in "aeiou":
        return word[:-1] + ("IES" if word.isupper() else "ies")
    if lower.endswith(("s", "x", "z", "ch", "sh")):
        return word + ("ES" if word.isupper() else "es")
    return word + ("S" if word.isupper() else "s")


def singular(word):
    """cities -> city, boxes -> box, people -> person."""
    if not word:
        return word or ""
    lower = word.lower()
    if lower in SINGULAR:
        return _same_case(word, SINGULAR[lower])
    if lower in IRREGULAR:
        return word
    if lower.endswith("ies") and len(lower) > 3:
        return word[:-3] + ("Y" if word.isupper() else "y")
    if lower.endswith(("sses", "shes", "ches", "xes", "zes")):
        return word[:-2]
    if lower.endswith("s") and not lower.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def possessive(name):
    """Anna -> Anna's, James -> James'."""
    if not name:
        return ""
    name = str(name)
    return f"{name}'" if name.lower().endswith("s") else f"{name}'s"


def proper(text):
    """first_name -> First Name."""
    return str(text or "").replace("_", " ").title()


def normalize(text):
    """"Hello, World!" -> "hello_world": safe for ids, keys and file names."""
    text = re.sub(r"[^a-z0-9_]+", "_", str(text or "").lower())
    return re.sub(r"_+", "_", text).strip("_")


def to_snake(name):
    """OrderItem, order-item, Order Item -> order_item."""
    name = re.sub(r"[\s\-]+", "_", str(name or "").strip())
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name)
    return re.sub(r"_+", "_", name).lower().strip("_")


def to_camel(name):
    """order_item -> OrderItem."""
    return "".join(part.capitalize() for part in to_snake(name).split("_"))


def wordcount(text):
    return len(str(text).split()) if text else 0


def initials(name, letters=2):
    """Anna Kovács -> AK (for avatars and badges)."""
    parts = [p for p in re.split(r"[\s._-]+", str(name or "")) if p]
    return "".join(p[0] for p in parts[:letters]).upper()


def sentence(items, last="and"):
    """["a", "b", "c"] -> "a, b and c"."""
    items = [str(i) for i in items or []]
    if len(items) < 2:
        return "".join(items)
    return f"{', '.join(items[:-1])} {last} {items[-1]}"


def mask_email(email):
    """anna@example.com -> a***@example.com (show who without showing the whole address)."""
    local, at, domain = str(email or "").partition("@")
    return f"{local[:1]}***@{domain}" if at else str(email or "")


ADJECTIVES = (
    "amber", "bold", "brave", "bright", "brisk", "calm", "clever", "cosmic", "crisp", "curious", "dapper",
    "eager", "fancy", "fluffy", "gentle", "giddy", "golden", "happy", "hidden", "honest", "jolly", "keen",
    "kind", "lively", "lucky", "mellow", "merry", "mighty", "misty", "nimble", "noble", "plucky", "polite",
    "proud", "quick", "quiet", "rapid", "rosy", "rustic", "shiny", "silent", "silver", "sleepy", "snappy",
    "sunny", "swift", "tidy", "tiny", "upbeat", "vivid", "warm", "wild", "wise", "witty", "zesty",
)
NOUNS = (
    "acorn", "badger", "beacon", "breeze", "brook", "canyon", "cedar", "comet", "coral", "cricket", "dune",
    "ember", "falcon", "fern", "flask", "fox", "garnet", "glacier", "harbor", "hawk", "heron", "island",
    "jasper", "kettle", "lantern", "lark", "maple", "meadow", "meteor", "moss", "nebula", "oak", "orbit",
    "otter", "panda", "pebble", "pine", "planet", "quartz", "raven", "reef", "river", "rocket", "sparrow",
    "spruce", "summit", "thistle", "tiger", "tulip", "valley", "walrus", "willow", "wren", "yak", "zephyr",
)


def random_words(count=2, sep="-", number=False):
    """Friendly random names: "brave-otter". For invite links, project names, demo data.

    Adjectives first, a noun last. number=True adds 10-99 ("brave-otter-42") to make clashes rarer.
    Uses the secrets module, but it isn't a password: use generate_token() for anything secret.
    """
    words = [secrets.choice(ADJECTIVES) for _ in range(max(count, 1) - 1)] + [secrets.choice(NOUNS)]
    if number:
        words.append(str(10 + secrets.randbelow(90)))
    return sep.join(words)


CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def random_code(length=6):
    """Short codes that are easy to read and type: "K7QX2M". For vouchers, invites, order references."""
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(length))
