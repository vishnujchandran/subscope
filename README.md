# subscope

`subscope` is a production-style Python CLI for passive subdomain enumeration.
It wraps common external tools, merges their outputs, normalizes results, and writes clean reports.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .[dev]
python -m subscope --domain example.com --out ./output --json
```

## Features

- Accepts a target domain and output directory
- Wraps installed passive tools:
  - `subfinder`
  - `assetfinder`
  - `amass` (passive mode)
- Skips missing tools gracefully with warnings
- Normalizes output (`*.` stripping, lowercase)
- Validates discovered domains
- Deduplicates and sorts results
- Emits:
  - `subdomains.txt`
  - `stats.md`
  - optional `stats.json` via `--json`
- Structured logging with per-run correlation ID (`run_id`)
- Concurrent tool execution via `--workers`
- Atomic output writes to avoid partial files
- Resolved absolute binary paths per tool for clearer execution provenance
- Bounded subprocess output capture to avoid unbounded memory growth
- Dashboard bind safety guard (remote bind requires explicit opt-in)

## Installation

### 1) Clone repository

```bash
git clone git@github.com:vishnujchandran/subscope.git
cd subscope
```

### 2) Create and activate a virtual environment (recommended)

```bash
python -m venv .venv
source .venv/bin/activate
```

> On Windows (PowerShell): `./.venv/Scripts/Activate.ps1`

> Works in both `bash` and `zsh`.

### 3) Install package and dev dependencies

```bash
python -m pip install --upgrade pip setuptools wheel
python -m pip install -e .[dev]
```

### 4) External tool prerequisites (optional but recommended)

Install one or more:

- `subfinder`
- `assetfinder`
- `amass`

If a tool is not installed, `subscope` will skip it automatically.

#### Kali/Linux quick install

```bash
sudo apt update
sudo apt install -y golang-go amass
go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
go install github.com/tomnomnom/assetfinder@latest
```

#### Add Go tools to PATH (important)

Use the profile file for your current shell:

```bash
# bash users
echo 'export PATH="$PATH:$HOME/go/bin"' >> ~/.bashrc
source ~/.bashrc

# zsh users
echo 'export PATH="$PATH:$HOME/go/bin"' >> ~/.zshrc
source ~/.zshrc
```

> Do not `source ~/.bashrc` from `zsh` (or the reverse), or completion errors may appear.

## Commands

```bash
# Run tests
pytest

# Lint / type / security checks
ruff check .
mypy subscope
bandit -q -r subscope
pip-audit

# Run as module
python -m subscope --domain example.com --out ./output

# Run installed script
subscope --domain example.com --out ./output
```

## Usage

### Module execution

```bash
python -m subscope --domain example.com --out ./output
```

### Script entry point

```bash
subscope --domain example.com --out ./output
```

### Additional examples

```bash
# Use only selected tools
python -m subscope --domain example.com --tools subfinder,assetfinder

# Raise timeout per tool to 180s
python -m subscope --domain example.com --timeout 180

# Emit JSON stats as well
python -m subscope --domain example.com --json

# Parallelize tool runs (default workers=3)
python -m subscope --domain example.com --workers 3

# Serve local dashboard over HTTP after run
python -m subscope --domain example.com --json --serve-dashboard --host 127.0.0.1 --port 8000

# Remote dashboard bind (explicitly opt-in)
python -m subscope --domain example.com --serve-dashboard --host 0.0.0.0 --allow-remote-dashboard

# Debug logging
python -m subscope --domain example.com --debug
```

## Output format

With `--out ./output`, files are written to a per-domain, per-run directory:

- `./output/<domain>/<run_id>/subdomains.txt` — sorted, unique domains
- `./output/<domain>/<run_id>/stats.md` — markdown summary (includes run ID, status, tool breakdown)
- `./output/<domain>/<run_id>/stats.json` — optional machine-readable stats (includes `run_id` and run `status`)
- `./output/<domain>/latest/*` — snapshot of most recent run for quick access
- `./output/<domain>/runs.jsonl` — append-only run history for analytics
- `./output/<domain>/dashboard.html` — auto-generated local dashboard from run history

If `--serve-dashboard` is enabled, browse dashboards via:
- `http://127.0.0.1:8000/<domain>/dashboard.html`

Run statuses:
- `success`: all selected tools succeeded
- `partial`: at least one selected tool succeeded
- `failure`: no selected tools succeeded

Each execution gets a new `run_id`, so previous run outputs are not overwritten.

## Troubleshooting

### No results returned

- Check target domain correctness.
- Verify at least one supported tool is installed and working.
- Try `--debug` to inspect tool command behavior.

### Tool not found warnings

This is expected if tools are not installed. Example warning:

- `tool=subfinder status=skipped reason=not_installed`

Install the missing binaries and retry.

Verify tool paths:

```bash
which subfinder
which assetfinder
which amass
```

If installed but still not found, ensure `$HOME/go/bin` is in the correct shell profile (`~/.bashrc` for bash, `~/.zshrc` for zsh), then run:

```bash
hash -r
```

### Permission errors writing output

Use a writable path with `--out`, e.g. `--out ./output`.

### Remote dashboard bind refused

By default, `--serve-dashboard` only allows local bind targets (`127.0.0.1`, `localhost`, `::1`).
If you intentionally need remote access, pass `--allow-remote-dashboard`.

### Incident handling

A starter operational runbook is available at `docs/runbook.md`.

Release instructions are in `docs/release.md`.

## Roadmap

- Optional resolver-based active validation mode
- Output format plugins (CSV/NDJSON)
- Tool adapter interface for easier extension
- Retry/backoff policy for flaky tool execution

## Legal disclaimer

> This tool is for authorized security testing, CTFs, and lab environments only.  
> Do not use against systems you do not own or lack explicit permission to test.

## License

MIT
# subscope
