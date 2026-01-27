#!/usr/bin/env python3
"""
HTTP server for Whoop API integration.
This server exposes HTTP endpoints to query the Whoop API for cycles, recovery, sleep, and workout data.
Uses the whoopy library (v0.3.0+) with OAuth2 authentication.
"""

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
import logging
from fastapi import FastAPI, HTTPException
import uvicorn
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

# Create FastAPI app
app = FastAPI(
    title="Whoop API Server",
    description="HTTP server for Whoop API integration using whoopy",
    version="2.0.0",
)

# Initialize Whoop client
whoop_client: Optional[WhoopClient] = None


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
        logger.error(f"Config file not found. Please create config/whoop_config.json")
        return

    if not token_path.exists():
        logger.error(
            f"Token file not found. Please run 'python src/test_auth.py' first."
        )
        return

    try:
        whoop_client = WhoopClient.from_config(
            config_path=str(config_path), token_path=str(token_path)
        )
        logger.info("Successfully initialized Whoopy Client")
    except Exception as e:
        logger.error(f"Initialization failed: {str(e)}")


@app.get("/auth/status")
def check_auth_status() -> Dict[str, Any]:
    """Check if we're authenticated with Whoop."""
    if not whoop_client:
        return {"authenticated": False, "message": "Not authenticated with Whoop"}

    try:
        profile = whoop_client.user.get_profile()
        return {
            "authenticated": True,
            "message": "Successfully authenticated with Whoop",
            "profile": _serialize_model(profile),
        }
    except Exception as e:
        return {"authenticated": False, "message": f"Authentication error: {str(e)}"}


@app.get("/user/profile")
def get_user_profile() -> Dict[str, Any]:
    """Get the user's profile from Whoop."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        profile = whoop_client.user.get_profile()
        return _serialize_model(profile)
    except Exception as e:
        logger.error(f"Error getting profile: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/user/measurements")
def get_user_measurements() -> Dict[str, Any]:
    """Get the user's body measurements from Whoop."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        measurements = whoop_client.user.get_body_measurements()
        return _serialize_model(measurements)
    except Exception as e:
        logger.error(f"Error getting measurements: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cycles/latest")
def get_latest_cycle() -> Dict[str, Any]:
    """Get the latest cycle data from Whoop."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        end = datetime.now()
        start = end - timedelta(days=2)

        cycles = whoop_client.cycles.get_all(start=start, end=end)
        if not cycles:
            raise HTTPException(status_code=404, detail="No cycle data available")

        return _serialize_model(cycles[0])
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting latest cycle: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cycles")
def get_cycles(days: int = 10) -> List[Dict[str, Any]]:
    """Get multiple cycles from Whoop API."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        end = datetime.now()
        start = end - timedelta(days=days)

        cycles = whoop_client.cycles.get_all(start=start, end=end)
        if not cycles:
            raise HTTPException(status_code=404, detail="No cycle data available")

        return [_serialize_model(c) for c in cycles]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting cycles: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cycles/{cycle_id}")
def get_cycle_by_id(cycle_id: int) -> Dict[str, Any]:
    """Get a specific cycle by ID."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        cycle = whoop_client.cycles.get_by_id(cycle_id)
        if not cycle:
            raise HTTPException(status_code=404, detail=f"Cycle {cycle_id} not found")
        return _serialize_model(cycle)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting cycle {cycle_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/strain/average")
def get_average_strain(days: int = 7) -> Dict[str, Any]:
    """Calculate average strain over the specified number of days."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        end = datetime.now()
        start = end - timedelta(days=days)

        cycles = whoop_client.cycles.get_all(start=start, end=end)
        if not cycles:
            raise HTTPException(status_code=404, detail="No cycle data available")

        strains = [
            c.score.strain for c in cycles if c.score and c.score.strain is not None
        ]
        if not strains:
            raise HTTPException(status_code=404, detail="No strain data available")

        return {
            "average_strain": sum(strains) / len(strains),
            "min_strain": min(strains),
            "max_strain": max(strains),
            "days_analyzed": days,
            "samples": len(strains),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error calculating strain: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sleep/latest")
def get_latest_sleep() -> Dict[str, Any]:
    """Get the latest sleep data from Whoop."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        end = datetime.now()
        start = end - timedelta(days=2)

        sleeps = whoop_client.sleep.get_all(start=start, end=end)
        if not sleeps:
            raise HTTPException(status_code=404, detail="No sleep data available")

        return _serialize_model(sleeps[0])
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting latest sleep: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sleep")
def get_sleeps(days: int = 10) -> List[Dict[str, Any]]:
    """Get multiple sleep entries from Whoop API."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        end = datetime.now()
        start = end - timedelta(days=days)

        sleeps = whoop_client.sleep.get_all(start=start, end=end)
        if not sleeps:
            raise HTTPException(status_code=404, detail="No sleep data available")

        return [_serialize_model(s) for s in sleeps]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting sleeps: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sleep/{sleep_id}")
def get_sleep_by_id(sleep_id: str) -> Dict[str, Any]:
    """Get a specific sleep entry by ID."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        sleep = whoop_client.sleep.get_by_id(sleep_id)
        if not sleep:
            raise HTTPException(status_code=404, detail=f"Sleep {sleep_id} not found")
        return _serialize_model(sleep)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting sleep {sleep_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sleep/average")
def get_average_sleep(days: int = 7) -> Dict[str, Any]:
    """Calculate average sleep duration over the specified number of days."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        end = datetime.now()
        start = end - timedelta(days=days)

        sleeps = whoop_client.sleep.get_all(start=start, end=end)
        if not sleeps:
            raise HTTPException(status_code=404, detail="No sleep data available")

        # Filter for main sleeps only (not naps)
        durations = [
            s.duration_hours
            for s in sleeps
            if s.duration_hours is not None and not s.nap
        ]
        if not durations:
            raise HTTPException(status_code=404, detail="No main sleep data available")

        return {
            "average_sleep_hours": sum(durations) / len(durations),
            "min_sleep_hours": min(durations),
            "max_sleep_hours": max(durations),
            "days_analyzed": days,
            "samples": len(durations),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error calculating average sleep: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/workouts")
def get_workouts(days: int = 14) -> List[Dict[str, Any]]:
    """Get multiple workout entries from Whoop API."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        end = datetime.now()
        start = end - timedelta(days=days)

        workouts = whoop_client.workouts.get_all(start=start, end=end)
        if not workouts:
            raise HTTPException(status_code=404, detail="No workout data available")

        return [_serialize_model(w) for w in workouts]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting workouts: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/workouts/{workout_id}")
def get_workout_by_id(workout_id: str) -> Dict[str, Any]:
    """Get a specific workout by ID."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        workout = whoop_client.workouts.get_by_id(workout_id)
        if not workout:
            raise HTTPException(
                status_code=404, detail=f"Workout {workout_id} not found"
            )
        return _serialize_model(workout)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting workout {workout_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/recovery/{cycle_id}")
def get_recovery_for_cycle(cycle_id: int) -> Dict[str, Any]:
    """Get recovery data for a specific cycle."""
    if not whoop_client:
        raise HTTPException(status_code=401, detail="Not authenticated with Whoop")

    try:
        recovery = whoop_client.recovery.get_for_cycle(cycle_id)
        if not recovery:
            raise HTTPException(
                status_code=404, detail=f"Recovery for cycle {cycle_id} not found"
            )
        return _serialize_model(recovery)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting recovery for cycle {cycle_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


def main() -> None:
    """Main entry point for the server."""
    try:
        logger.info("Starting Whoop HTTP Server...")
        initialize_whoop_client()
        uvicorn.run(app, host="0.0.0.0", port=8000)
    except Exception as e:
        logger.error(f"Server error: {str(e)}", exc_info=True)
        raise


if __name__ == "__main__":
    main()
