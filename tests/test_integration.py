"""Integration tests that connect to real WHOOP API.

Run with: uv run pytest -m integration
Skip with: uv run pytest -m "not integration"

Requirements:
- Valid config/whoop_config.json
- Valid config/.whoop_token.json (run: uv run python src/test_auth.py)
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import whoop_server
from whoop_server import initialize_whoop_client


@pytest.fixture(scope="module", autouse=True)
def setup_whoop_client():
    """Initialize WHOOP client before running integration tests."""
    initialize_whoop_client()
    if whoop_server.whoop_client is None:
        pytest.skip("WHOOP client not initialized - missing config or token")


def is_auth_error(result: dict) -> bool:
    """Check if result indicates an authentication/token error."""
    if "error" not in result:
        return False
    error = result["error"].lower()
    return "token" in error or "auth" in error or "401" in error


# --- User Tools ---


@pytest.mark.integration
def test_check_auth_status():
    """Verify check_auth_status returns valid response."""
    result = whoop_server.check_auth_status.fn()

    if is_auth_error(result):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    assert "authenticated" in result
    if result["authenticated"]:
        assert "profile" in result
        print("✓ Authenticated")


@pytest.mark.integration
def test_get_user_profile():
    """Verify get_user_profile returns valid data from real API."""
    result = whoop_server.get_user_profile.fn()

    if is_auth_error(result):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    assert "error" not in result, f"API returned error: {result.get('error')}"
    assert "profile" in result
    assert "timestamp" in result
    print("✓ User profile retrieved")


@pytest.mark.integration
def test_get_user_body_measurements():
    """Verify get_user_body_measurements returns valid data."""
    result = whoop_server.get_user_body_measurements.fn()

    if is_auth_error(result):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    assert "error" not in result, f"API returned error: {result.get('error')}"
    assert "measurements" in result
    assert "timestamp" in result
    print("✓ Body measurements retrieved")


# --- Cycle Tools ---


@pytest.mark.integration
def test_get_latest_cycle():
    """Verify get_latest_cycle returns valid data from real API."""
    result = whoop_server.get_latest_cycle.fn()

    if is_auth_error(result):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    if "error" in result:
        assert result["error"] == "No cycle data available"
        print("⚠ No cycle data available")
    else:
        assert "cycle" in result
        assert "timestamp" in result
        print(f"✓ Latest cycle retrieved, strain: {result.get('strain', 'N/A')}")


@pytest.mark.integration
def test_get_cycles():
    """Verify get_cycles returns list of cycles."""
    result = whoop_server.get_cycles.fn(days=7)

    if is_auth_error(result[0] if result else {}):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    assert isinstance(result, list)
    if result and "error" not in result[0]:
        assert "cycle" in result[0]
        print(f"✓ Retrieved {len(result)} cycles")
    else:
        print("⚠ No cycle data available")


@pytest.mark.integration
def test_get_average_strain():
    """Verify average strain calculation works with real data."""
    result = whoop_server.get_average_strain.fn(days=7)

    if is_auth_error(result):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    if "error" in result:
        assert result["error"] in [
            "No cycle data available",
            "No strain data available",
        ]
        print("⚠ No strain data available")
    else:
        assert "average_strain" in result
        avg = result["average_strain"]
        assert 0 <= avg <= 21, f"Strain {avg} outside valid range"
        print(f"✓ Average strain: {avg:.2f}")


# --- Sleep Tools ---


@pytest.mark.integration
def test_get_latest_sleep():
    """Verify get_latest_sleep returns valid data."""
    result = whoop_server.get_latest_sleep.fn()

    if is_auth_error(result):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    if "error" in result:
        assert result["error"] == "No sleep data available"
        print("⚠ No sleep data available")
    else:
        assert "sleep" in result
        assert "timestamp" in result
        print("✓ Latest sleep retrieved")


@pytest.mark.integration
def test_get_sleeps():
    """Verify get_sleeps returns list of sleep entries."""
    result = whoop_server.get_sleeps.fn(days=7)

    if is_auth_error(result[0] if result else {}):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    assert isinstance(result, list)
    if result and "error" not in result[0]:
        assert "sleep" in result[0]
        print(f"✓ Retrieved {len(result)} sleep entries")
    else:
        print("⚠ No sleep data available")


@pytest.mark.integration
def test_get_sleep_for_cycle():
    """Verify get_sleep_for_cycle works with a real cycle."""
    cycles_result = whoop_server.get_cycles.fn(days=7)

    if is_auth_error(cycles_result[0] if cycles_result else {}):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    if not cycles_result or "error" in cycles_result[0]:
        pytest.skip("No cycles available to test sleep")

    cycle_id = cycles_result[0]["cycle"]["id"]
    result = whoop_server.get_sleep_for_cycle.fn(cycle_id=cycle_id)

    if "error" in result:
        print(f"⚠ No sleep for cycle {cycle_id}")
    else:
        assert "sleep" in result
        assert "timestamp" in result
        print(f"✓ Sleep retrieved for cycle {cycle_id}")


@pytest.mark.integration
def test_get_average_sleep_hours():
    """Verify average sleep calculation works with real data."""
    result = whoop_server.get_average_sleep_hours.fn(days=7)

    if is_auth_error(result):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    if "error" in result:
        assert result["error"] in [
            "No sleep data available",
            "No main sleep duration data available",
        ]
        print("⚠ No sleep duration data available")
    else:
        assert "average_sleep_hours" in result
        avg = result["average_sleep_hours"]
        assert 0 <= avg <= 24, f"Sleep hours {avg} outside valid range"
        print(f"✓ Average sleep: {avg:.2f} hours")


# --- Workout Tools ---


@pytest.mark.integration
def test_get_workouts():
    """Verify get_workouts returns list of workouts."""
    result = whoop_server.get_workouts.fn(days=14)

    if is_auth_error(result[0] if result else {}):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    assert isinstance(result, list)
    if result and "error" not in result[0]:
        assert "workout" in result[0]
        print(f"✓ Retrieved {len(result)} workouts")
    else:
        print("⚠ No workout data available")


@pytest.mark.integration
def test_get_workouts_by_sport():
    """Verify get_workouts_by_sport filters workouts by sport type."""
    # First get some workouts to see what sports are available
    all_workouts = whoop_server.get_workouts.fn(days=30)

    if is_auth_error(all_workouts[0] if all_workouts else {}):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    if not all_workouts or "error" in all_workouts[0]:
        pytest.skip("No workouts available to test sport filtering")

    # Extract a sport name from available workouts
    sport_name = all_workouts[0]["workout"].get("sport_name")
    if not sport_name:
        pytest.skip("No sport name found in workout data")

    result = whoop_server.get_workouts_by_sport.fn(sport_name=sport_name, days=30)

    if is_auth_error(result[0] if result else {}):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    assert isinstance(result, list)
    if result and "error" not in result[0]:
        assert "workout" in result[0]
        # Verify all returned workouts match the sport
        for workout_data in result:
            assert workout_data["workout"]["sport_name"] == sport_name
        print(f"✓ Retrieved {len(result)} '{sport_name}' workouts")
    else:
        print(f"⚠ No workouts available for sport '{sport_name}'")


# --- Recovery Tools ---


@pytest.mark.integration
def test_get_recoveries():
    """Verify get_recoveries returns list of recovery entries."""
    result = whoop_server.get_recoveries.fn(days=7)

    if is_auth_error(result[0] if result else {}):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    assert isinstance(result, list)
    if result and "error" not in result[0]:
        assert "recovery" in result[0]
        print(f"✓ Retrieved {len(result)} recovery entries")
    else:
        print("⚠ No recovery data available")


@pytest.mark.integration
def test_get_health_summary():
    """Verify get_health_summary returns combined health data."""
    result = whoop_server.get_health_summary.fn(days=3)

    if is_auth_error(result):
        pytest.skip("Token expired - run: uv run python src/test_auth.py")

    if "error" in result:
        print(f"⚠ Health summary error: {result['error']}")
    else:
        assert "daily_summaries" in result
        assert "days_analyzed" in result
        summaries = result["daily_summaries"]
        if summaries:
            first = summaries[0]
            assert "recovery" in first
            assert "strain" in first
            recovery_score = first["recovery"].get("score")
            print(f"✓ Health summary: {len(summaries)} days, first recovery: {recovery_score}%")
        else:
            print("⚠ No daily summaries available")
