"""Minimal tests for whoop_server module."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from whoop_server import _serialize_model


class TestSerializeModel:
    """Test the _serialize_model helper function."""

    def test_serialize_none(self):
        """Test that None is returned as None."""
        assert _serialize_model(None) is None

    def test_serialize_dict(self):
        """Test that dictionaries are properly serialized."""
        data = {"key": "value", "number": 42}
        result = _serialize_model(data)
        assert result == {"key": "value", "number": 42}

    def test_serialize_list(self):
        """Test that lists are properly serialized."""
        data = [1, 2, 3, "test"]
        result = _serialize_model(data)
        assert result == [1, 2, 3, "test"]

    def test_serialize_nested(self):
        """Test nested dict/list serialization."""
        data = {"list": [1, 2, {"nested": "value"}], "key": "value"}
        result = _serialize_model(data)
        assert result == {"list": [1, 2, {"nested": "value"}], "key": "value"}

    def test_serialize_primitive(self):
        """Test that primitive types pass through unchanged."""
        assert _serialize_model("string") == "string"
        assert _serialize_model(42) == 42
        assert _serialize_model(3.14) == 3.14
        assert _serialize_model(True) is True
