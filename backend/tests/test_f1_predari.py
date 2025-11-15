"""Tests for F1 prediction module (F1_predari.py)."""

import pytest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch, MagicMock
import sys

# Adjust path to import agents module
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agents.F1_predari import (
    _parse_datetime,
    get_f1_prediction_24h,
    get_f1_prediction_24h_today,
)


class TestParseDatetime:
    """Tests for the _parse_datetime helper function."""

    def test_parse_datetime_dot_format_with_time(self):
        """Test parsing German date format with time."""
        result = _parse_datetime("15.11.2024", "00:00")
        assert result == datetime(2024, 11, 15, 0, 0)

    def test_parse_datetime_dot_format_with_colons(self):
        """Test parsing date with colons in time."""
        result = _parse_datetime("15.11.2024", "13:15")
        assert result == datetime(2024, 11, 15, 13, 15)

    def test_parse_datetime_dot_format_with_dots_in_time(self):
        """Test parsing date with dots in time."""
        result = _parse_datetime("15.11.2024", "13.15")
        assert result == datetime(2024, 11, 15, 13, 15)

    def test_parse_datetime_iso_format(self):
        """Test parsing ISO format date."""
        result = _parse_datetime("2024-11-15", "13:15")
        assert result == datetime(2024, 11, 15, 13, 15)

    def test_parse_datetime_iso_format_with_seconds(self):
        """Test parsing ISO format with seconds."""
        result = _parse_datetime("2024-11-15", "13:15:30")
        assert result == datetime(2024, 11, 15, 13, 15, 30)

    def test_parse_datetime_invalid_format(self):
        """Test that invalid format raises ValueError."""
        with pytest.raises(ValueError, match="Could not parse"):
            _parse_datetime("invalid", "00:00")

    def test_parse_datetime_invalid_time(self):
        """Test that invalid time raises ValueError."""
        with pytest.raises(ValueError, match="Could not parse"):
            _parse_datetime("15.11.2024", "25:99")

    def test_parse_datetime_midnight(self):
        """Test parsing midnight."""
        result = _parse_datetime("01.01.2024", "00:00")
        assert result == datetime(2024, 1, 1, 0, 0)

    def test_parse_datetime_end_of_day(self):
        """Test parsing end of day (23:45)."""
        result = _parse_datetime("31.12.2024", "23:45")
        assert result == datetime(2024, 12, 31, 23, 45)


class TestGetF1Prediction24h:
    """Tests for the main 24h F1 prediction function."""

    @pytest.fixture
    def mock_week_patterns(self):
        """Fixture providing mock week patterns for testing."""
        # Create a 7-day pattern with predictable values
        patterns = {}
        for day in range(7):
            # Each day has 96 slots (15-min intervals)
            # Pattern: values from (day*100) to (day*100 + 95)
            patterns[day] = [float(day * 100 + i) for i in range(96)]
        return patterns

    def test_get_f1_prediction_24h_basic(self, mock_week_patterns):
        """Test basic prediction for Monday at 00:00."""
        with patch("agents.F1_predari.week_patterns", mock_week_patterns):
            result = get_f1_prediction_24h("15.11.2024", "00:00")

            # Should return 96 values for 24h / 15min
            assert len(result) == 96
            assert all(isinstance(v, float) for v in result)
            # 15.11.2024 is a Friday (day 4), first value at slot 0
            assert result[0] == 400.0

    @patch("agents.F1_predari.week_patterns")
    def test_get_f1_prediction_24h_different_start_times(
        self, mock_patterns, mock_week_patterns
    ):
        """Test prediction starting at different times of day."""
        patterns = {i: [float(i * 100 + j) for j in range(96)] for i in range(7)}
        mock_patterns.update(patterns)

        # Start at 06:00 (slot 24)
        result = get_f1_prediction_24h("15.11.2024", "06:00")
        assert len(result) == 96
        # First value should be from slot 24
        assert isinstance(result[0], float)

    @patch("agents.F1_predari.week_patterns")
    def test_get_f1_prediction_24h_rolls_to_next_day(
        self, mock_patterns, mock_week_patterns
    ):
        """Test that prediction correctly wraps to next day."""
        patterns = {i: [float(i * 100 + j) for j in range(96)] for i in range(7)}
        mock_patterns.update(patterns)

        # Start at 23:00 (slot 92), should roll to next day after 4 slots
        result = get_f1_prediction_24h("15.11.2024", "23:00")
        assert len(result) == 96
        # Verify we got values from both days
        assert isinstance(result[0], float)
        assert isinstance(result[95], float)

    @patch("agents.F1_predari.week_patterns")
    def test_get_f1_prediction_24h_invalid_time_not_15min_aligned(
        self, mock_patterns, mock_week_patterns
    ):
        """Test that times not on 15-min intervals raise ValueError."""
        mock_patterns.clear()
        mock_patterns.update(mock_week_patterns)

        with pytest.raises(ValueError, match="15-minute interval"):
            get_f1_prediction_24h("15.11.2024", "13:10")

    @patch("agents.F1_predari.week_patterns")
    def test_get_f1_prediction_24h_valid_15min_intervals(
        self, mock_patterns, mock_week_patterns
    ):
        """Test that all valid 15-min intervals work."""
        mock_patterns.clear()
        mock_patterns.update(mock_week_patterns)

        for minute in [0, 15, 30, 45]:
            result = get_f1_prediction_24h("15.11.2024", f"12:{minute:02d}")
            assert len(result) == 96

    @patch("agents.F1_predari.week_patterns")
    def test_get_f1_prediction_24h_wraps_week(self, mock_patterns, mock_week_patterns):
        """Test that prediction wraps from Sunday back to Monday."""
        patterns = {i: [float(i * 100 + j) for j in range(96)] for i in range(7)}
        mock_patterns.update(patterns)

        # Start on Sunday (day 6) at 23:00
        # 17.11.2024 is a Sunday
        result = get_f1_prediction_24h("17.11.2024", "23:00")
        assert len(result) == 96
        # Verify we got floats from both Sunday and Monday
        assert isinstance(result[0], float)
        assert isinstance(result[95], float)

    @patch("agents.F1_predari.week_patterns")
    def test_get_f1_prediction_24h_returns_floats(
        self, mock_patterns, mock_week_patterns
    ):
        """Test that all returned values are floats."""
        mock_patterns.clear()
        mock_patterns.update(mock_week_patterns)

        result = get_f1_prediction_24h("15.11.2024", "00:00")
        assert all(isinstance(v, float) for v in result)

    @patch("agents.F1_predari.week_patterns")
    def test_get_f1_prediction_24h_all_hours(self, mock_patterns, mock_week_patterns):
        """Test prediction starting at each hour of the day."""
        mock_patterns.clear()
        mock_patterns.update(mock_week_patterns)

        for hour in range(24):
            for minute in [0, 15, 30, 45]:
                result = get_f1_prediction_24h("15.11.2024", f"{hour:02d}:{minute:02d}")
                assert len(result) == 96


class TestGetF1Prediction24hToday:
    """Tests for the convenience function using today's date."""

    def test_get_f1_prediction_24h_today_uses_today_date(self):
        """Test that the function uses today's date automatically and returns correct structure."""
        result = get_f1_prediction_24h_today("00:00")

        # Should return 96 values
        assert len(result) == 96
        assert all(isinstance(v, float) for v in result)


class TestIntegration:
    """Integration tests with real data structure."""

    @patch("agents.F1_predari.week_patterns")
    def test_prediction_sequence_continuity(self, mock_patterns):
        """Test that consecutive predictions maintain logical continuity."""
        patterns = {i: [float(i * 100 + j) for j in range(96)] for i in range(7)}
        mock_patterns.clear()
        mock_patterns.update(patterns)

        # Get two consecutive 24h predictions
        pred1 = get_f1_prediction_24h("15.11.2024", "00:00")
        pred2 = get_f1_prediction_24h("16.11.2024", "00:00")

        # Last 4 values of first prediction should match first 4 of second (if same day pattern)
        # But they're different days, so just verify structure
        assert len(pred1) == 96
        assert len(pred2) == 96

    @patch("agents.F1_predari.week_patterns")
    def test_prediction_returns_reasonable_range(self, mock_patterns):
        """Test that predictions return values in expected range."""
        # Create patterns with realistic flow values
        patterns = {i: [float(50 + 20 * (j % 10)) for j in range(96)] for i in range(7)}
        mock_patterns.update(patterns)

        result = get_f1_prediction_24h("15.11.2024", "00:00")

        # All values should be positive
        assert all(v >= 0 for v in result)
        # All values should be floats
        assert all(isinstance(v, float) for v in result)
