![WHOOP MCP Server Banner](banner.jpeg)

# WHOOP MCP Server

_(unofficial)_

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![MCP](https://img.shields.io/badge/MCP-Compatible-green.svg)](https://modelcontextprotocol.io)

A Model Context Protocol (MCP) server that provides access to the WHOOP API, allowing AI assistants like Claude Code, Cursor, etc. to query your cycles, recovery, sleep, strain, and workout data.

> Originally inspired by [ctvidic/whoop-mcp-server](https://github.com/ctvidic/whoop-mcp-server)

## Quick Start

### 1. Install Dependencies

```bash
# Install uv if you don't have it
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone and install
git clone https://github.com/0ptim/whoop-mcp-server.git
cd whoop-mcp-server
uv sync

# Optional: Install dev dependencies (for contributing)
uv sync --all-extras
uv run pre-commit install  # Sets up pre-commit hooks
```

### 2. Get WHOOP API Credentials

1. Go to [WHOOP Developer Dashboard](https://developer-dashboard.whoop.com/)
2. Accept the API terms of use
3. Create a team (any name works)
4. Click **"CREATE APP"**:
   - **Name:** `MCP` (or any name)
   - **Contact:** Your email
   - **Privacy Policy URL:** `https://example.com` (not verified for personal apps)
   - **Redirect URLs:** `http://localhost:1234`
   - **Scopes:** Select all
5. Click **"CREATE APP"** and copy your **Client ID** and **Client Secret**

### 3. Configure the Server

```bash
# Copy the example config
cp config/whoop_config.example.json config/whoop_config.json
```

Edit `config/whoop_config.json` and fill in your credentials:

```json
{
  "client_id": "YOUR_CLIENT_ID",
  "client_secret": "YOUR_CLIENT_SECRET",
  "redirect_uri": "http://localhost:1234"
}
```

### 4. Authenticate with WHOOP

Run the authentication script to complete the OAuth flow:

```bash
uv run python src/test_auth.py
```

A browser will open for you to authorize the app. After authorizing, copy the entire redirect URL and paste it back in the terminal. Your token will be saved for future use.

### 5. Configure your MCP Client

As this varies by client, please refer to your client's documentation.

```json
{
  "servers": {
    "WHOOP": {
      "command": "uv",
      "args": [
        "--directory",
        "/ABSOLUTE/PATH/TO/whoop-mcp-server",
        "run",
        "python",
        "src/whoop_server.py"
      ]
    }
  }
}
```

> **Note:** Replace `/ABSOLUTE/PATH/TO/whoop-mcp-server` with the actual path to this cloned repository.

## Available Tools

Once connected, your agent can use these tools to query your WHOOP data:

### User Data

- `check_auth_status` - Verify authentication status
- `get_user_profile` - Get your profile information
- `get_user_body_measurements` - Get height, weight, and max heart rate

### Health Summary

- `get_health_summary(days)` - **Recommended for health analysis!** Get a comprehensive daily summary combining recovery (score, HRV, RHR), sleep (hours, performance, efficiency), and strain data

### Detailed Data

- `get_recoveries(days)` - Get recovery entries with HRV, RHR, recovery score, SpO2, and skin temperature
- `get_sleeps(days)` - Get sleep entries with stage breakdown, efficiency, and respiratory rate
- `get_cycles(days)` - Get cycle data with strain scores, heart rate, and calories
- `get_workouts(days, sport?)` - Get workouts, optionally filtered by sport (e.g., 'running', 'weightlifting')

### Averages

- `get_average_strain(days)` - Calculate average strain over a period
- `get_average_sleep_hours(days)` - Calculate average sleep duration

## Troubleshooting

### Authentication issues

1. Delete `config/.whoop_token.json` and re-run `uv run python src/test_auth.py`
2. Ensure your redirect URI in the WHOOP Developer Dashboard matches `http://localhost:1234`

### Token expired

The token auto-refreshes, but if issues persist:

```bash
rm config/.whoop_token.json
uv run python src/test_auth.py
```

## Development

### Code Quality Tools

This project uses modern Python tooling (2026 best practices):

- **Ruff** - Ultra-fast linter AND formatter (replaces Black, Flake8, isort, pyupgrade)
- **MyPy** - Type checking
- **Pre-commit hooks** - Automated checks before every commit

```bash
# Format code
uv run ruff format src/

# Lint and auto-fix issues
uv run ruff check src/ --fix

# Type check
uv run mypy src/

# Setup pre-commit hooks (auto-runs all checks on commit)
uv run pre-commit install
```

### Testing

Run tests with pytest:

```bash
# Run all tests
uv run pytest

# Run only integration tests (requires valid WHOOP token)
uv run pytest -m integration

# Run only unit tests (no API connection needed)
uv run pytest -m "not integration"
```

## License

MIT License - see LICENSE file for details.
