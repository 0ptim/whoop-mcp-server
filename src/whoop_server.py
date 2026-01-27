#!/usr/bin/env python3
"""
MCP server for Whoop API integration.
This server exposes methods to query the Whoop API for cycles, recovery, sleep, and workout data.
Uses the whoopy library (v0.3.0+) with OAuth2 authentication.
"""

import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from fastmcp import FastMCP
from whoopy import WhoopClient

# Configure logging
logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr,
)
# Set our logger to INFO so we see our own messages
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Create MCP server
mcp = FastMCP("Whoop API MCP Server")

# Initialize Whoop client
whoop_client: WhoopClient | None = None


def _serialize_model(obj: Any) -> Any:
    """Convert Pydantic models to dictionaries, handling nested objects."""
    if obj is None:
        return None
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if isinstance(obj, list):
        return [_serialize_model(item) for item in obj]
    if isinstance(obj, dict):
        return {k: _serialize_model(v) for k, v in obj.items()}
    return obj


def initialize_whoop_client() -> None:
    """Initialize the Whoop client using config file and saved token."""
    global whoop_client

    config_path = Path(__file__).parent.parent / "config" / "whoop_config.json"
    token_path = Path(__file__).parent.parent / "config" / ".whoop_token.json"

    logger.info(f"Looking for config at: {config_path}")
    logger.info(f"Looking for token at: {token_path}")

    if not config_path.exists():
        logger.error("Config file not found. Please create config/whoop_config.json")
        logger.error(f"Expected config at: {config_path}")
        return

    if not token_path.exists():
        logger.error(
            "Token file not found. Please run 'python src/test_auth.py' first to authenticate."
        )
        return

    try:
        # Initialize client from config and token files
        whoop_client = WhoopClient.from_config(
            config_path=str(config_path), token_path=str(token_path)
        )
        logger.info("Successfully initialized Whoopy Client")
    except Exception as e:
        logger.error(f"Initialization failed: {str(e)}")
        logger.error("You may need to authenticate first. Run: python src/test_auth.py")


@mcp.tool()
def check_auth_status() -> dict[str, Any]:
    """
    Check if we're authenticated with Whoop.

    Returns:
        Dictionary containing authentication status and profile info if available
    """
    if not whoop_client:
        return {"authenticated": False, "message": "Not authenticated with Whoop"}

    try:
        # Test authentication by getting profile
        profile = whoop_client.user.get_profile()
        return {
            "authenticated": True,
            "message": "Successfully authenticated with Whoop",
            "profile": _serialize_model(profile),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        return {"authenticated": False, "message": f"Authentication error: {str(e)}"}


@mcp.tool()
def get_user_profile() -> dict[str, Any]:
    """
    Get the user's profile from Whoop.

    Returns:
        Dictionary containing user profile data
    """
    if not whoop_client:
        return {"error": "Not authenticated with Whoop"}

    try:
        profile = whoop_client.user.get_profile()
        return {
            "profile": _serialize_model(profile),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error getting user profile: {str(e)}")
        return {"error": str(e)}


@mcp.tool()
def get_user_body_measurements() -> dict[str, Any]:
    """
    Get the user's body measurements from Whoop.

    Returns:
        Dictionary containing height (meters), weight (kg), and max heart rate
    """
    if not whoop_client:
        return {"error": "Not authenticated with Whoop"}

    try:
        measurements = whoop_client.user.get_body_measurements()
        return {
            "measurements": _serialize_model(measurements),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error getting body measurements: {str(e)}")
        return {"error": str(e)}


@mcp.tool()
def get_latest_cycle() -> dict[str, Any]:
    """
    Get the latest cycle data from Whoop.

    Returns:
        Dictionary containing the latest cycle data including strain score
    """
    if not whoop_client:
        return {"error": "Not authenticated with Whoop"}

    try:
        end = datetime.now()
        start = end - timedelta(days=2)

        cycles = whoop_client.cycles.get_all(start=start, end=end)
        logger.debug(f"Received {len(cycles)} cycles")

        if not cycles:
            return {"error": "No cycle data available"}

        latest_cycle = cycles[0]
        cycle_data = _serialize_model(latest_cycle)

        # Extract strain if available
        strain = None
        if latest_cycle.score:
            strain = latest_cycle.score.strain

        return {
            "cycle": cycle_data,
            "strain": strain,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error getting latest cycle: {str(e)}")
        return {"error": str(e)}


@mcp.tool()
def get_cycles(days: int = 10) -> list[dict[str, Any]]:
    """
    Get multiple cycles from Whoop API.

    Args:
        days: Number of days to fetch (default: 10)

    Returns:
        List of cycle data dictionaries
    """
    if not whoop_client:
        return [{"error": "Not authenticated with Whoop"}]

    try:
        end = datetime.now()
        start = end - timedelta(days=days)

        cycles = whoop_client.cycles.get_all(start=start, end=end)
        if not cycles:
            return [{"error": "No cycle data available"}]

        return [
            {"cycle": _serialize_model(cycle), "timestamp": datetime.now().isoformat()}
            for cycle in cycles
        ]
    except Exception as e:
        logger.error(f"Error getting cycles: {str(e)}")
        return [{"error": str(e)}]


@mcp.tool()
def get_cycle_by_id(cycle_id: int) -> dict[str, Any]:
    """
    Get a specific cycle by its ID from Whoop API.

    Args:
        cycle_id: The ID of the cycle to retrieve

    Returns:
        Dictionary containing the cycle data
    """
    if not whoop_client:
        return {"error": "Not authenticated with Whoop"}

    try:
        cycle = whoop_client.cycles.get_by_id(cycle_id)
        if not cycle:
            return {"error": f"No cycle found with ID {cycle_id}"}
        return {
            "cycle": _serialize_model(cycle),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error getting cycle {cycle_id}: {str(e)}")
        return {"error": str(e)}


@mcp.tool()
def get_average_strain(days: int = 7) -> dict[str, Any]:
    """
    Calculate average strain over the specified number of days.

    Args:
        days: Number of days to analyze (default: 7)

    Returns:
        Dictionary containing average strain data
    """
    if not whoop_client:
        return {"error": "Not authenticated with Whoop"}

    try:
        end = datetime.now()
        start = end - timedelta(days=days)

        cycles = whoop_client.cycles.get_all(start=start, end=end)
        if not cycles:
            return {"error": "No cycle data available"}

        # Extract strain values from scored cycles
        strains = []
        for cycle in cycles:
            if cycle.score and cycle.score.strain is not None:
                strains.append(cycle.score.strain)

        if not strains:
            return {"error": "No strain data available"}

        return {
            "average_strain": sum(strains) / len(strains),
            "min_strain": min(strains),
            "max_strain": max(strains),
            "days_analyzed": days,
            "samples": len(strains),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error calculating average strain: {str(e)}")
        return {"error": str(e)}


@mcp.tool()
def get_recovery_for_cycle(cycle_id: int) -> dict[str, Any]:
    """
    Get recovery data for a specific cycle.

    Args:
        cycle_id: The ID of the cycle to get recovery for

    Returns:
        Dictionary containing the recovery data
    """
    if not whoop_client:
        return {"error": "Not authenticated with Whoop"}

    try:
        recovery = whoop_client.recovery.get_for_cycle(cycle_id)
        if not recovery:
            return {"error": f"No recovery found for cycle {cycle_id}"}
        return {
            "recovery": _serialize_model(recovery),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error getting recovery for cycle {cycle_id}: {str(e)}")
        return {"error": str(e)}


@mcp.tool()
def get_recoveries(days: int = 10) -> list[dict[str, Any]]:
    """
    Get multiple recovery entries from Whoop API.

    Args:
        days: Number of days to fetch (default: 10)

    Returns:
        List of recovery data dictionaries
    """
    if not whoop_client:
        return [{"error": "Not authenticated with Whoop"}]

    try:
        end = datetime.now()
        start = end - timedelta(days=days)

        recoveries = whoop_client.recovery.get_all(start=start, end=end)
        if not recoveries:
            return [{"error": "No recovery data available"}]

        return [
            {
                "recovery": _serialize_model(recovery),
                "timestamp": datetime.now().isoformat(),
            }
            for recovery in recoveries
        ]
    except Exception as e:
        logger.error(f"Error getting recoveries: {str(e)}")
        return [{"error": str(e)}]


@mcp.tool()
def get_sleep_for_cycle(cycle_id: int) -> dict[str, Any]:
    """
    Get sleep data for a specific cycle.

    Args:
        cycle_id: The ID of the cycle to get sleep for

    Returns:
        Dictionary containing the sleep data for the cycle
    """
    if not whoop_client:
        return {"error": "Not authenticated with Whoop"}

    try:
        sleep = whoop_client.cycles.get_sleep(cycle_id)
        if not sleep:
            return {"error": f"No sleep found for cycle {cycle_id}"}
        return {
            "sleep": _serialize_model(sleep),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error getting sleep for cycle {cycle_id}: {str(e)}")
        return {"error": str(e)}


@mcp.tool()
def get_latest_sleep() -> dict[str, Any]:
    """
    Get the latest sleep data from Whoop.

    Returns:
        Dictionary containing the latest sleep data
    """
    if not whoop_client:
        return {"error": "Not authenticated with Whoop"}

    try:
        end = datetime.now()
        start = end - timedelta(days=2)

        sleeps = whoop_client.sleep.get_all(start=start, end=end)
        if not sleeps:
            return {"error": "No sleep data available"}

        latest_sleep = sleeps[0]
        return {
            "sleep": _serialize_model(latest_sleep),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error getting latest sleep: {str(e)}")
        return {"error": str(e)}


@mcp.tool()
def get_sleeps(days: int = 10) -> list[dict[str, Any]]:
    """
    Get multiple sleep entries from Whoop API.

    Args:
        days: Number of days to fetch (default: 10)

    Returns:
        List of sleep data dictionaries
    """
    if not whoop_client:
        return [{"error": "Not authenticated with Whoop"}]

    try:
        end = datetime.now()
        start = end - timedelta(days=days)

        sleeps = whoop_client.sleep.get_all(start=start, end=end)
        if not sleeps:
            return [{"error": "No sleep data available"}]

        return [
            {"sleep": _serialize_model(sleep), "timestamp": datetime.now().isoformat()}
            for sleep in sleeps
        ]
    except Exception as e:
        logger.error(f"Error getting sleeps: {str(e)}")
        return [{"error": str(e)}]


@mcp.tool()
def get_sleep_by_id(sleep_id: str) -> dict[str, Any]:
    """
    Get a specific sleep entry by its ID from Whoop API.

    Args:
        sleep_id: The UUID of the sleep entry to retrieve

    Returns:
        Dictionary containing the sleep data
    """
    if not whoop_client:
        return {"error": "Not authenticated with Whoop"}

    try:
        sleep = whoop_client.sleep.get_by_id(sleep_id)
        if not sleep:
            return {"error": f"No sleep found with ID {sleep_id}"}
        return {
            "sleep": _serialize_model(sleep),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error getting sleep {sleep_id}: {str(e)}")
        return {"error": str(e)}


@mcp.tool()
def get_workouts(days: int = 10) -> list[dict[str, Any]]:
    """
    Get multiple workout entries from Whoop API.

    Args:
        days: Number of days to fetch (default: 10)

    Returns:
        List of workout data dictionaries
    """
    if not whoop_client:
        return [{"error": "Not authenticated with Whoop"}]

    try:
        end = datetime.now()
        start = end - timedelta(days=days)

        workouts = whoop_client.workouts.get_all(start=start, end=end)
        if not workouts:
            return [{"error": "No workout data available"}]

        return [
            {
                "workout": _serialize_model(workout),
                "timestamp": datetime.now().isoformat(),
            }
            for workout in workouts
        ]
    except Exception as e:
        logger.error(f"Error getting workouts: {str(e)}")
        return [{"error": str(e)}]


@mcp.tool()
def get_workout_by_id(workout_id: str) -> dict[str, Any]:
    """
    Get a specific workout by its ID from Whoop API.

    Args:
        workout_id: The UUID of the workout to retrieve

    Returns:
        Dictionary containing the workout data
    """
    if not whoop_client:
        return {"error": "Not authenticated with Whoop"}

    try:
        workout = whoop_client.workouts.get_by_id(workout_id)
        if not workout:
            return {"error": f"No workout found with ID {workout_id}"}
        return {
            "workout": _serialize_model(workout),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error getting workout {workout_id}: {str(e)}")
        return {"error": str(e)}


@mcp.tool()
def get_workouts_by_sport(sport_name: str, days: int = 10) -> list[dict[str, Any]]:
    """
    Get workouts filtered by sport type from Whoop API.

    Args:
        sport_name: Name of the sport (e.g., 'running', 'cycling', 'weightlifting')
        days: Number of days to fetch (default: 10)

    Returns:
        List of workout data dictionaries for the specified sport
    """
    if not whoop_client:
        return [{"error": "Not authenticated with Whoop"}]

    try:
        end = datetime.now()
        start = end - timedelta(days=days)

        workouts = whoop_client.workouts.get_by_sport(sport_name=sport_name, start=start, end=end)
        if not workouts:
            return [{"error": f"No workout data available for sport '{sport_name}'"}]

        return [
            {
                "workout": _serialize_model(workout),
                "timestamp": datetime.now().isoformat(),
            }
            for workout in workouts
        ]
    except Exception as e:
        logger.error(f"Error getting workouts for sport {sport_name}: {str(e)}")
        return [{"error": str(e)}]


@mcp.tool()
def get_average_sleep_hours(days: int = 7) -> dict[str, Any]:
    """
    Calculate average sleep duration over the specified number of days.

    Args:
        days: Number of days to analyze (default: 7)

    Returns:
        Dictionary containing average sleep statistics
    """
    if not whoop_client:
        return {"error": "Not authenticated with Whoop"}

    try:
        end = datetime.now()
        start = end - timedelta(days=days)

        sleeps = whoop_client.sleep.get_all(start=start, end=end)
        if not sleeps:
            return {"error": "No sleep data available"}

        # Extract sleep durations (exclude naps if needed)
        durations = []
        for sleep in sleeps:
            if sleep.duration_hours is not None and not sleep.nap:
                durations.append(sleep.duration_hours)

        if not durations:
            return {"error": "No main sleep duration data available"}

        return {
            "average_sleep_hours": sum(durations) / len(durations),
            "min_sleep_hours": min(durations),
            "max_sleep_hours": max(durations),
            "days_analyzed": days,
            "samples": len(durations),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error calculating average sleep: {str(e)}")
        return {"error": str(e)}


def main() -> None:
    """Main entry point for the server."""
    try:
        logger.info("Starting Whoop MCP Server...")
        initialize_whoop_client()
        logger.info("Running MCP server with stdio transport")
        mcp.run(transport="stdio")
    except Exception as e:
        logger.error(f"Server error: {str(e)}", exc_info=True)
        raise


if __name__ == "__main__":
    main()
