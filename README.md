# AquaStock

AquaStock is a local-first Python CLI for newer freshwater aquarium keepers. It
turns a tank size, filter flow, and species list into a clear stocking estimate,
compatibility findings, and a week-by-week water-change and testing plan. Reports
export to Markdown or JSON, and an optional OpenAI-compatible endpoint (Ollama by
default) can explain the result in plain English.

**Education only.** AquaStock is a planning estimate, not veterinary advice and
not a replacement for a liquid test kit. Fish health depends on cycling,
temperature stability, maintenance, and daily observation.

## Why this exists

New keepers usually collect stocking advice one forum reply at a time. One
thread says "one inch per gallon," another says the filter is fine, and a third
mentions a temperature problem only after the fish are already home. The pieces
are hard to compare, and nobody hands you a written maintenance plan.

AquaStock puts those pieces in one place: tank volume, filter flow, adult fish
size, temperature, pH, schooling needs, and temperament. You get a report you can
read before buying fish, export for your own notes, or hand to someone helping
you. It is deliberately local-first and small enough to understand.

## What it does

- Estimates bioload from tank volume, filter GPH, adult fish size, and a
  species-specific waste factor.
- Flags a filter that is too weak or too strong for the tank.
- Flags minimum tank size, schooling minimums, betta groups, fin-nipping pairs,
  semi-aggressive pairs, and predator/prey risk.
- Finds the shared safe temperature and pH range, or explains the conflict.
- Builds a four-week (or custom) water-change and testing schedule.
- Exports the same analysis as formatted text, Markdown, or JSON.
- Optionally asks a local Ollama model, or any OpenAI-compatible endpoint, for a
  short plain-language explanation. The report works even if the model is offline.
- Includes 26 beginner-friendly freshwater fish and invertebrate profiles.

## Quick start without installing

Run these commands from the project folder. They use only the Python standard
library:

```bash
PYTHONPATH=src python3 -m aquastock \
  --gallons 29 \
  --filter-gph 150 \
  --temp 77 \
  --stock "neon tetra=10" \
  --stock "bronze cory=6" \
  --stock "honey gourami=1"
```

List supported species:

```bash
PYTHONPATH=src python3 -m aquastock --list-species
```

The example above should report 17 fish, **20.91 / 29 load units (72.1%)**,
**Comfortable**, and no findings. If your numbers differ, check the tank volume,
filter GPH, and species spelling.

## Install as an `aquastock` command

Python 3.10 or newer is required.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
aquastock --version
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

If your environment cannot reach a package index, use the no-install commands
above. If `setuptools` is already available, this also works without a package
index:

```bash
python -m pip install -e . --no-build-isolation
```

## Usage

### Check a stocking plan

```bash
aquastock --gallons 29 --filter-gph 150 --temp 77 \
  --stock "neon tetra=10" \
  --stock "bronze cory=6" \
  --stock "honey gourami=1"
```

Accepted `--stock` forms:

```text
--stock "neon tetra=8"
--stock "neon tetra:8"
--stock "neon tetra x 8"
--stock "neon tetra 8"
--stock "neon tetra"
--stock "neon tetra=4, bronze cory=6"
```

Repeat `--stock` as many times as needed. Duplicate species are merged.

If `--filter-gph` is omitted, AquaStock assumes 5x turnover and says so in the
report. If `--temp` or `--ph` is omitted, it uses the middle of the range shared
by every selected species. The output is intentionally honest: it shows the
species that conflict rather than hiding a mismatch behind one average.

If the filter box only gives a model number, look up its rated gallons per hour
in the manual or the manufacturer's page. Use the rated flow, not the tank size.

### Export Markdown and JSON

```bash
aquastock --gallons 29 --filter-gph 150 \
  --stock "neon tetra=10" \
  --stock "bronze cory=6" \
  --markdown stocking-report.md \
  --json stocking-report.json
```

Write only one format to a file, without printing the report:

```bash
aquastock --gallons 20 --filter-gph 100 \
  --stock "zebra danio=6" \
  --format json --output stocking-report.json
```

Print Markdown instead of text:

```bash
aquastock --gallons 20 --filter-gph 100 \
  --stock "zebra danio=6" --format markdown
```

### Plan a new or cycling tank

Fish-in cycles need more testing and a gentler schedule:

```bash
aquastock --gallons 20 --filter-gph 100 \
  --stock "zebra danio=6" \
  --new-tank --weeks 6
```

The new-tank plan adds daily ammonia and nitrite reminders, a 25% water-change
floor, and a final-week note about confirming a completed cycle.

### Explain the result with a local model

The default endpoint is Ollama at `http://localhost:11434/v1` with model
`llama3.2`. Start Ollama and pull a model first:

```bash
ollama serve
ollama pull llama3.2
```

Then add `--explain`:

```bash
aquastock --gallons 29 --filter-gph 150 \
  --stock "neon tetra=8" \
  --stock "bronze cory=6" \
  --explain
```

Use another OpenAI-compatible server or model:

```bash
aquastock --gallons 29 --filter-gph 150 \
  --stock "neon tetra=8" \
  --explain \
  --llm-base http://localhost:11434/v1 \
  --llm-model llama3.2 \
  --llm-timeout 30
```

Environment variables can set defaults:

```bash
export AQUASTOCK_LLM_BASE="http://localhost:11434/v1"
export AQUASTOCK_LLM_MODEL="llama3.2"
```

If the endpoint requires a bearer token, set `AQUASTOCK_API_KEY` in your
environment. AquaStock never writes the key to a report, log, or repository. No
key is needed for the default local Ollama setup.

If the model is unavailable, the command still exits successfully, prints the
normal report, and includes a short "Not available" note. It does not retry
forever or hide the rest of the analysis.

### List species

```bash
aquastock --list-species
aquastock --list-species --format markdown
aquastock --list-species --format json --output species.json
```

## Options

| Option | Purpose |
| --- | --- |
| `--gallons` | Tank volume in US gallons. Required for an analysis. |
| `--filter-gph` | Filter flow in gallons per hour. Default: assumed 5x turnover. |
| `--stock` | Species and count. Repeatable; accepts the forms shown above. |
| `--temp` | Target temperature in F. Default: midpoint of the shared range. |
| `--ph` | Target pH. Default: midpoint of the shared range. |
| `--weeks` | Schedule length, 1-52. Default: 4. |
| `--new-tank` | Use a fish-in cycling schedule with daily ammonia/nitrite testing. |
| `--format` | `text`, `markdown`, or `json` for stdout or `--output`. |
| `--output` | Write the selected format to a file. |
| `--markdown` | Also write a Markdown report. |
| `--json` | Also write a JSON report. |
| `--explain` | Ask an OpenAI-compatible endpoint for a plain explanation. |
| `--llm-base` | OpenAI-compatible base URL. Default: `http://localhost:11434/v1`. |
| `--llm-model` | Model name. Default: `llama3.2`. |
| `--llm-timeout` | Explanation timeout in seconds. Default: 30. |
| `--list-species` | Print the built-in species table. |
| `--version` | Print the version. |

## How to read the findings

| Label | Meaning | What to do |
| --- | --- | --- |
| **ERROR** | A hard conflict or capacity problem | Change the stock, filter, or tank before adding fish. |
| **WARNING** | A risk that needs judgment | Watch behavior, test the water, and adjust. |
| **INFO** | An assumption AquaStock made | Supply the missing value if you have it. |

A completed report exits with code 0 even when it contains an `ERROR` finding,
because the report itself succeeded. For scripts, read `status.code` and
`findings` from the JSON output. `status.code` is `ok`, `review`, or
`needs_changes`.

## How the estimate works

AquaStock uses a transparent planning formula:

```text
load per fish = (adult size in inches / 2)^2 * species waste factor
capacity      = min(nominal gallons, filter GPH / 5)
load percent  = total load / capacity * 100
```

A fish that is twice as long is not treated as eight times the waste of a tiny
tetra; body area and a species waste factor are a better beginner estimate than
raw body volume. Tank capacity is limited by the weaker of the tank volume and
the filter's 5x turnover support. A 20-gallon tank with a 50 GPH filter, for
example, is treated as a 10-unit capacity and gets a low-flow warning.

Load bands are:

| Load | Label | Meaning |
| --- | --- | --- |
| Up to 75% | Comfortable | Room to grow, assuming the cycle is stable. |
| 75-90% | Near capacity | Do not add much more. |
| 90-100% | At capacity | Treat as full; monitor nitrate carefully. |
| Over 100% | Overstocked | Remove fish, upgrade filtration, or use a larger tank. |

Temperature and pH use the overlap shared by every selected species. If there is
no overlap, AquaStock names the species at each edge of the conflict. Compatibility
checks cover minimum tank size, schooling counts, betta groups, fin nippers versus
long fins, two semi-aggressive species, and predator/prey size differences. Shelled
nerite snails are exempt from the predator-size rule because an angelfish is not
expected to eat one; small shrimp remain flagged.

The built-in profiles are care summaries for planning, not a definitive species
database. When a source disagrees with AquaStock, use the more conservative range
and verify with a current species-specific guide.

## Water-change and testing plan

The routine schedule starts at 20% weekly for a lightly loaded tank and increases
to 25%, 35%, or 50% as the estimated load rises. A severely overstocked plan gets
two 40% changes per week. Week one records a full baseline panel (ammonia,
nitrite, nitrate, pH, GH/KH, temperature); later weeks focus on nitrate and
temperature, with ammonia/nitrite added when the load is high or at month end.

For a new tank, the plan adds daily ammonia and nitrite testing, a 25% water-change
floor, and a reminder not to rinse filter media in tap water. Nitrate is not the
only measure of health, which is why the schedule still asks you to observe fish
behavior and use a liquid test kit.

## Tests

The test suite uses only local code and mocked HTTP responses. It does not need a
network connection, API key, or running Ollama instance.

```bash
python3 -m pytest
```

The suite currently covers species data, stock parsing, bioload math, filter
limits, temperature/pH conflicts, compatibility warnings, schedule generation,
text/Markdown/JSON rendering, CLI exit codes, file exports, environment handling,
and the OpenAI-compatible request path with failure cases.

## Project layout

```text
src/aquastock/
  cli.py          command-line parsing and file exports
  calculator.py   bioload, water-parameter, and compatibility analysis
  data.py         built-in species profiles and lookup
  explain.py      optional OpenAI-compatible plain-English explanation
  models.py       typed data structures
  report.py       text, Markdown, JSON, and species renderers
  schedule.py     water-change and testing calendar
tests/            offline pytest suite
```

## Privacy and safety

- No API keys, personal data, or secrets are stored in this repository.
- Ollama runs locally by default; nothing leaves the machine unless you point
  `--llm-base` at a remote server.
- The LLM prompt contains only the tank, species, load, findings, and schedule
  data printed in the report. Do not add personal information to species names or
  notes.
- AquaStock does not diagnose disease, prescribe medication, or replace a
  veterinarian or a test kit.

## Limitations

- Freshwater community planning only; no saltwater, reef, pond, or breeding plans.
- Filter GPH is a proxy. Media volume, flow pattern, and biological maturity are
  not measured.
- The bioload model is an estimate. Two tanks with the same numbers can behave
  differently because of feeding, plants, stocking history, and maintenance.
- The built-in list is deliberately small and beginner-focused. It is not a full
  species database.
- Compatibility rules are heuristics; individual fish can still surprise you.
- The optional explanation depends on the model you choose and can be incorrect.
  The deterministic report is the source of truth.

## License

MIT License. Copyright (c) 2026 Asdale Dynamics, LLC.

Built by Asdale Dynamics, LLC. Education only.
