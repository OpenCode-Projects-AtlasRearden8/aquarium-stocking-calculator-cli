# AquaStock status

Built on 2026-12-04 by Asdale Dynamics, LLC.

## What was built

AquaStock is a local-first Python CLI that helps new freshwater aquarium keepers
check a stocking plan before buying fish. It includes:

- A bioload estimate from tank gallons, filter GPH, adult fish size, and a
  species waste factor.
- A 26-species beginner freshwater reference with temperature, pH, minimum tank
  size, schooling minimum, temperament, fin-nipping, and predator traits.
- Compatibility findings for weak/strong filtration, overstocking, minimum tank
  size, schooling counts, multiple bettas, fin-nippers with long-finned fish,
  two semi-aggressive species, and predator/prey size risk. Shelled nerite snails
  are exempt from the predator-size rule; small shrimp are not.
- Shared temperature and pH range calculation, plus a conflict explanation when
  no shared range exists.
- A four-week (configurable) water-change and testing schedule with an optional
  fish-in cycling mode.
- Text, Markdown, and JSON output, including file exports.
- An optional OpenAI-compatible explanation path, defaulting to Ollama at
  `http://localhost:11434/v1` with model `llama3.2`. Failures are reported but
  never break the deterministic report.
- Daily-test notes for pH conflicts as well as temperature conflicts in a new
  or cycling tank.
- An offline pytest suite, README, MIT LICENSE, `.gitignore`, and this status file.

## How to run

No installation, using the Python standard library only:

```bash
PYTHONPATH=src python3 -m aquastock \
  --gallons 29 \
  --filter-gph 150 \
  --temp 77 \
  --stock "neon tetra=10" \
  --stock "bronze cory=6" \
  --stock "honey gourami=1"
```

Export both formats:

```bash
PYTHONPATH=src python3 -m aquastock \
  --gallons 29 --filter-gph 150 \
  --stock "neon tetra=10" --stock "bronze cory=6" \
  --markdown report.md --json report.json
```

List species:

```bash
PYTHONPATH=src python3 -m aquastock --list-species
```

Optional local AI explanation:

```bash
PYTHONPATH=src python3 -m aquastock \
  --gallons 29 --filter-gph 150 \
  --stock "neon tetra=8" --explain
```

Run the tests:

```bash
python3 -m pytest
```

## Verification results

- `python3 -m pytest` - **101 passed** in 0.35s, no network required.
- `python3 -m compileall -q src tests` - passed.
- Built a wheel with `python3 -m pip wheel . --no-build-isolation`; the wheel
  contains the LICENSE and all 11 Python modules.
- Installed that wheel into a temporary virtual environment with
  `pip install --no-index --no-deps`; `aquastock --version` printed `0.1.0` and
  the installed console script produced valid JSON with a 72.1% load.
- Example 29-gallon community report ran successfully: 17 fish, 20.91/29 load
  units (72.1%), Comfortable, no findings.
- Markdown export was generated and inspected; JSON export parsed with
  `json.load` and contained the expected 4 schedule weeks.
- An editable install was also verified with
  `pip install -e . --no-build-isolation`; the resulting `aquastock --version`
  command printed `aquastock 0.1.0`.
- The `--explain` path against an unreachable endpoint exited 0, printed the
  normal report, and showed a graceful "Not available" note.
- `idea.md` was written first with VERDICT: BUILD before implementation.
- README quality review added a "Why this exists" section, a verified example,
  filter-GPH guidance, a findings legend, and the JSON status behavior.
- Quality-gate tests check the exact LICENSE line, README Usage/credit, the
  `idea.md` verdict, the package version, and the absence of workflow files.
- No `.github/workflows` files, remote repositories, keys, or personal data were
  added. All work is local.

## Known gaps

- Freshwater community planning only; saltwater, reef, pond, and breeding plans
  are out of scope.
- Filter GPH is a proxy for biological capacity. Media volume, flow pattern,
  filter maturity, plants, feeding, and maintenance are not modeled.
- The species list is intentionally small (26) and beginner-focused; custom
  species import or a full database is not implemented.
- Bioload is an estimate, not a test-kit reading. The tool does not diagnose
  disease, prescribe medication, or replace observation.
- Compatibility rules are heuristics. Individual fish can still behave
  unexpectedly. The predator rule is size-based; the `prey_risk` trait keeps
  shelled nerite snails out of that warning, but unusual pairs can still be wrong.
- A completed report exits 0 even when findings include an ERROR. There is no
  `--strict` flag yet; scripts should inspect JSON `status.code` and `findings`.
- No GUI or web interface; the tool is intentionally a CLI.
- The optional explanation depends on the selected model and can be wrong. The
  deterministic report is the source of truth.
- Schedule state is generated fresh each run; there is no saved history,
  reminders, or tracking of past test results.
- Verified on Python 3.13 in this environment. The code targets Python 3.10+ but
  was not exercised on every older interpreter here.
- No CI workflows were added, per instructions.
