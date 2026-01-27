# Whoop MCP Server

A Model Context Protocol (MCP) server that provides access to the Whoop API, allowing AI assistants like Claude to query your cycles, recovery, sleep, strain, and workout data.

## Quick Start

### 1. Install Dependencies

```bash
# Install uv if you don't have it
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone and install
git clone https://github.com/ctvidic/whoop-mcp-server.git
cd whoop-mcp-server
uv sync
```

### 2. Get Whoop API Credentials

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

# Edit with your credentials
```

Edit `config/whoop_config.json`:

```json
{
  "client_id": "YOUR_CLIENT_ID",
  "client_secret": "YOUR_CLIENT_SECRET",
  "redirect_uri": "http://localhost:1234"
}
```

### 4. Authenticate with Whoop

Run the authentication script to complete the OAuth flow:

```bash
uv run python src/test_auth.py
```

A browser will open for you to authorize the app. After authorizing, copy the entire redirect URL and paste it back in the terminal. Your token will be saved for future use.

### 5. Configure Claude Desktop

Add the server to your Claude Desktop configuration file:

- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "whoop": {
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

> **Note:** Replace `/ABSOLUTE/PATH/TO/whoop-mcp-server` with the actual path to your cloned repository. Use `pwd` to get this path.

Restart Claude Desktop to load the new configuration.

## Available Tools

Once connected, Claude can use these tools to query your Whoop data:

### User Data

- `check_auth_status` - Verify authentication status
- `get_user_profile` - Get your profile information
- `get_user_body_measurements` - Get height, weight, and max heart rate

### Cycles & Strain

- `get_latest_cycle` - Get the most recent cycle with strain score
- `get_cycles(days)` - Get cycles for the specified number of days
- `get_cycle_by_id(cycle_id)` - Get a specific cycle by ID
- `get_average_strain(days)` - Calculate average strain over a period

### Sleep

- `get_latest_sleep` - Get the most recent sleep data
- `get_sleeps(days)` - Get sleep entries for the specified number of days
- `get_sleep_by_id(sleep_id)` - Get a specific sleep entry by ID
- `get_average_sleep_hours(days)` - Calculate average sleep duration

### Recovery

- `get_recovery_for_cycle(cycle_id)` - Get recovery data for a specific cycle

### Workouts

- `get_workouts(days)` - Get workout entries for the specified number of days
- `get_workout_by_id(workout_id)` - Get a specific workout by ID

## Example Queries

Ask Claude questions like:

- "What's my recovery score for today?"
- "Show me my sleep data for the past week"
- "What's my average strain over the last 7 days?"
- "How much did I sleep on average this week?"
- "Show me my recent workouts"

## Troubleshooting

### Server not appearing in Claude Desktop

1. Check your `claude_desktop_config.json` syntax is valid JSON
2. Ensure the path to the project is absolute (not relative)
3. Restart Claude Desktop completely (Cmd+Q on macOS)
4. Check logs at `~/Library/Logs/Claude/mcp*.log` (macOS)

### Authentication issues

1. Delete `config/.whoop_token.json` and re-run `uv run python src/test_auth.py`
2. Ensure your redirect URI in the Whoop Developer Dashboard matches `http://localhost:1234`

### Token expired

The token auto-refreshes, but if issues persist:

```bash
rm config/.whoop_token.json
uv run python src/test_auth.py
```

## Project Structure

```
whoop-mcp-server/
├── src/
│   ├── whoop_server.py      # MCP server implementation
│   ├── whoop_http_server.py # HTTP API server (optional)
│   └── test_auth.py         # OAuth authentication script
├── config/
│   ├── whoop_config.example.json  # Example configuration
│   ├── whoop_config.json          # Your config (gitignored)
│   └── .whoop_token.json          # OAuth token (gitignored)
├── pyproject.toml
└── README.md
```

## License

MIT License - see LICENSE file for details.
