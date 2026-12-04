# 🔍 GEO & AI Search Readiness Auditor

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)

A fast, open-source Python CLI tool to audit websites for **Generative Engine Optimization (GEO)** and **AI Search Readiness** (ChatGPT, Perplexity, Claude, Google AI Overviews).

## ✨ Key Features

- **🤖 AI Bot Access Check (`robots.txt`)**: Verifies whether major AI crawlers (`GPTBot`, `OAI-SearchBot`, `ChatGPT-User`, `ClaudeBot`, `PerplexityBot`, `Google-Extended`) are allowed or blocked.
- **📄 `llms.txt` & `llms-full.txt` Validator**: Checks for the presence, HTTP status, and Markdown structure of emerging AI-indexing standards.
- **🧠 Content Extractability & Signal-to-Noise Ratio**: Measures clean readable Markdown text vs. raw HTML bloat to ensure LLM scrapers can easily parse your core content.
- **🏷️ Structured Data (`JSON-LD`) Detection**: Scans for embedded Schema.org graphs critical for Knowledge Graph entity resolution.
- **📊 Rich Terminal Dashboard & JSON Export**: Outputs a clean, color-coded audit table in your terminal or exports full diagnostics to JSON for CI/CD pipelines.

## 🚀 Installation

### Using `pip` or `uv` (Recommended)

```bash
pip install -e .
# Or using uv:
uv pip install -e .
```

### From Source

```bash
git clone https://github.com/congkiemsoatdibopth/geo-search-auditor.git
cd geo-search-auditor
pip install -r requirements.txt
```

## 💻 Usage

Audit a single URL:

```bash
geo-audit https://example.com
```

Audit and save detailed report to a JSON file:

```bash
geo-audit https://example.com --output report.json
```

Custom timeout and user-agent:

```bash
geo-audit https://example.com --timeout 15
```

## 🛠️ Project Structure

```text
geo-search-auditor/
├── src/
│   └── geo_auditor/
│       ├── __init__.py
│       ├── cli.py          # Typer CLI & Rich terminal output
│       ├── auditor.py      # Core async HTTP & HTML/GEO analysis engine
│       └── models.py       # Pydantic data models for structured reports
├── tests/
│   └── test_auditor.py     # Unit tests
├── pyproject.toml          # Modern Python packaging configuration
├── requirements.txt        # Direct dependencies
├── LICENSE                 # MIT License
└── README.md
```

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to check the [issues page](https://github.com/yourusername/geo-search-auditor/issues).

## 📝 License

Distributed under the MIT License. See `LICENSE` for more information.
