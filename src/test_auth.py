#!/usr/bin/env python3
"""
Test script for WHOOP OAuth authentication using whoopy library.
This will help complete the OAuth flow and save tokens for later use.
"""

import json
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from whoopy import WhoopClient


def main():
    config_path = Path(__file__).parent.parent / "config" / "whoop_config.json"
    token_path = Path(__file__).parent.parent / "config" / ".whoop_token.json"

    print(f"Config path: {config_path}")
    print(f"Token path: {token_path}")

    if not config_path.exists():
        print(f"ERROR: Config file not found at {config_path}")
        print("Please create config/whoop_config.json with your credentials")
        return

    # Load config to get credentials
    with open(config_path) as f:
        config = json.load(f)

    client_id = config.get("client_id")
    client_secret = config.get("client_secret")
    redirect_uri = config.get("redirect_uri", "http://localhost:1234")

    if not client_id or not client_secret:
        print("ERROR: Missing client_id or client_secret in config file")
        return

    print("\n=== Starting OAuth Authentication Flow ===\n")
    print("A browser will open for you to authorize the app.")
    print("After authorizing, you'll be redirected to a localhost URL.")
    print("Copy that ENTIRE URL and paste it back here.\n")

    try:
        # Use auth_flow to complete interactive OAuth
        # This will open browser and prompt for the redirect URL
        client = WhoopClient.auth_flow(
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            open_browser=True,
        )

        print("\n=== Authentication Successful! ===\n")

        # Save the token for later use
        client.save_token(str(token_path))
        print(f"Token saved to: {token_path}")

        # Test by getting profile
        print("\n=== Testing API Access ===\n")
        profile = client.user.get_profile()
        print(f"Hello, {profile.first_name} {profile.last_name}!")
        print(f"User ID: {profile.user_id}")
        print(f"Email: {profile.email}")

        print("\n=== All Done! You can now run the MCP server ===\n")

        # Close the client to avoid unclosed session warnings
        client.close()

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
