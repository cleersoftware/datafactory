# Cleer Data factory

Make realistic warehouse data in seconds, then look inside with SQL. For learning, analytics and solutions engineering.

![The generator, with a live floor plan](docs/generator.png)

![Picks per location, from above and from the front](docs/floor-plan.png)

You choose the building and the business. Cleer data factory then runs that warehouse day by day: trucks arrive, drivers put pallets away, pickers walk their orders, pick locations run low and get replenished, trucks leave. What you download is the log of all that work, plus every table around it.

Because the data comes from a simulation and not from random rows, it holds together:

- Stock in a location always equals what went in minus what came out, and it is never negative at any moment.
- Fast movers, busy hours, late orders, seasons and slow workers are really in there to be found.
- The same settings and seed always give the same data.

Every company, person and product is made up.

## Install

**macOS and Linux.** Open Terminal and paste:

```bash
curl -fsSL https://raw.githubusercontent.com/cleersoftware/datafactory/main/install.sh | sh
```

**Windows.** Open PowerShell and paste:

```powershell
irm https://raw.githubusercontent.com/cleersoftware/datafactory/main/install.ps1 | iex
```

That downloads the latest release and gives you a data factory icon. You don't need Python or administrator rights. Run the same line again to update. Your datasets stay in the `Data factory` folder in your home folder.

To remove it, use `curl -fsSL <the same link> | sh -s -- --uninstall`, or on Windows `$env:DATAFACTORY_UNINSTALL = 1` followed by the install line.

While the app is open, other programs can read the data at http://127.0.0.1:8765/api/. The Connect page shows how.

## Run it from the source

You need Python 3.10 or newer.

```bash
git clone https://github.com/cleersoftware/datafactory
cd datafactory
pip install -r requirements.txt
flask run
```

Open http://127.0.0.1:5000. There is nothing to configure and no account to make.

**In its own window:** `pip install -r requirements-desktop.txt`, then `python desktop/datafactory.py`.

**With Docker:** `docker compose up --build`, then open http://127.0.0.1:8000.

**Without the app at all:**

```bash
python -m warehouse make practice.sqlite3 --preset medium --seed 42
python -m warehouse sql practice.sqlite3 --for postgres > practice.sql
python -m warehouse check practice.sqlite3
```

## What you can do with it

- **Generate** three ready-made sizes or your own, down to the first bin, last bin and levels of each aisle.
- **Download** one SQLite file, a SQL script for PostgreSQL, MySQL/MariaDB or SQLite, or a zip of CSV files.
- **Query** in the SQL page, with a schema list, charts and CSV export. It is read-only, so nobody can break anything.
- **See** the building from above and from the front, coloured by picks, stock, zone or blocked locations.
- **Practise** on the Questions tab: about 160 questions in five levels, from counting rows to several CTEs. They ask about real orders, people and days in your dataset, tick off when you get them right, and open next to the SQL editor.
- **Connect** from Python, R, Excel or Power BI while it runs:

```python
import pandas as pd
items = pd.read_csv("http://127.0.0.1:5000/api/latest/items.csv")
```

| Size | Transactions | File | Time |
|---|---|---|---|
| Small: 30 days, 200 SKUs | 20,000 | 4 MB | under 1 second |
| Medium: 90 days, 800 SKUs | 275,000 | 64 MB | 8 seconds |
| Large: a year, 2,000 SKUs | 1,250,000 | 295 MB | 50 seconds |

## The data

18 tables. The main ones:

| Table | What it is |
|---|---|
| `items` | Item master: SKU, description, dimensions, weight, class, fragile, hazmat, lot control, pick location |
| `clients` | Companies that store goods here, with rates and service targets |
| `aisles`, `locations` | The racking. Codes read aisle-level-bin, like `001-02-0045`, with sizes, limits, blocks and x/y/z in metres |
| `users`, `shifts` | The crew and their clocked hours |
| `inbound`, `inbound_lines` | Deliveries, expected and received |
| `orders`, `order_lines` | Outbound orders with promised and real times |
| `transactions` | The log: opening, receive, putaway, replenish, pick, ship, count, adjust, move, return |
| `inventory` | Stock on hand at the end |

Also `suppliers`, `customers`, `carriers`, `shipments`, `daily_stock`, `dataset_info`, and three views with the joins already done. [The data dictionary](docs/data-dictionary.md) explains every column.

Reading the log: units always leave `from_location` and enter `to_location`. An empty `from_location` means they came from outside, an empty `to_location` means they left. A `COUNT` moves nothing and carries `expected_qty` and `counted_qty`.

Things to know: "now" is the last moment in the data, not today. That last day stops at 15:00, so there are open orders and work in progress. `abc_class` is the class from the last review, so some are out of date, as in real life.

## Changing it

- `warehouse/catalog.py`: products, companies, names, seasons. Only lists.
- `warehouse/config.py`: settings, limits and the ready-made sizes.
- `warehouse/schema.py`: every table and column. The files, dictionary and SQL page follow it.
- `warehouse/simulate.py`: how the warehouse works.
- `warehouse/questions.py`: the practice questions. Copy a block to add one.
- `blueprints/`, `templates/`, `static/`: the web app, made with [Lombik](https://pypi.org/project/lombik/).

After changing the simulator, run `python -m warehouse check <file>`. It replays the log and checks 18 rules.

## Releasing

Push a tag like `v1.0.0`. GitHub builds the app for Windows, Linux and both kinds of Mac, starts each one once, and publishes them as a release. The install commands always take the latest release.

The apps aren't signed. The install commands work anyway, but someone who downloads a file from the release page with a browser gets a warning from macOS or Windows.

If the repository isn't `cleersoftware/datafactory`, change that name in `install.sh`, `install.ps1` and this file.

## Security

Cleer's data factory is meant for your own computer. It has no login and listens on 127.0.0.1 only. Don't put it on the internet as it is: anyone could fill your disk with datasets. Your key, datasets and settings live in `instance/`, which git ignores.

## License

MIT, see [LICENSE](LICENSE).
