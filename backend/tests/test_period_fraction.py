"""Tests for _period_fraction — partial period projection logic."""

import calendar
from datetime import date
from unittest.mock import patch

import pytest

from app.api.routes.dashboard import _period_fraction


def _patch_today(d: date):
    return patch("app.api.routes.dashboard.date")


class TestMonthlyFraction:
    def test_first_day_of_month(self):
        today = date(2026, 4, 1)
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("monthly", m="2026-04")
        assert f == pytest.approx(1 / 30)

    def test_midmonth(self):
        today = date(2026, 4, 15)
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("monthly", m="2026-04")
        assert f == pytest.approx(15 / 30)

    def test_last_day_of_month(self):
        today = date(2026, 4, 30)
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("monthly", m="2026-04")
        assert f == pytest.approx(1.0)

    def test_past_month_is_complete(self):
        today = date(2026, 4, 15)
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("monthly", m="2026-03")
        assert f == 1.0

    def test_future_month_is_complete(self):
        today = date(2026, 4, 15)
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("monthly", m="2026-05")
        assert f == 1.0


class TestWeeklyFraction:
    def test_monday_is_partial(self):
        today = date(2026, 4, 13)  # Monday
        assert today.weekday() == 0
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("weekly", cur_week=today.strftime("%Y-%W"))
        assert f == pytest.approx(0.5 / 7)
        assert f < 0.99

    def test_sunday_is_still_partial(self):
        today = date(2026, 4, 19)  # Sunday
        assert today.weekday() == 6
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("weekly", cur_week=today.strftime("%Y-%W"))
        assert f == pytest.approx(6.5 / 7)
        assert f < 0.99  # must not be 1.0 — projection should still apply

    def test_past_week_is_complete(self):
        today = date(2026, 4, 19)  # week 2026-15
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("weekly", cur_week="2026-14")  # prior week
        assert f == 1.0


class TestYearlyFraction:
    def test_jan_1_is_partial(self):
        today = date(2026, 1, 1)
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("yearly", y="2026")
        assert f == pytest.approx(1 / 365)

    def test_midyear(self):
        today = date(2026, 7, 2)  # ~day 183 of 365
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("yearly", y="2026")
        day = today.timetuple().tm_yday
        assert f == pytest.approx(day / 365)

    def test_past_year_is_complete(self):
        today = date(2026, 4, 15)
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("yearly", y="2025")
        assert f == 1.0

    def test_leap_year_uses_366_days(self):
        today = date(2028, 7, 1)  # 2028 is a leap year
        assert calendar.isleap(2028)
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("yearly", y="2028")
        day = today.timetuple().tm_yday
        assert f == pytest.approx(day / 366)


class TestQuarterlyFraction:
    def test_first_day_of_q1(self):
        today = date(2026, 1, 1)
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("quarterly", cur_year=2026, cur_qi=0)
        assert f < 0.05  # ~1/90

    def test_midquarter(self):
        today = date(2026, 2, 14)  # ~45 days into Q1
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("quarterly", cur_year=2026, cur_qi=0)
        assert 0.4 < f < 0.6

    def test_past_quarter_is_complete(self):
        today = date(2026, 4, 15)  # Q2
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("quarterly", cur_year=2026, cur_qi=0)  # Q1 is past
        assert f == 1.0

    def test_different_year_is_complete(self):
        today = date(2026, 4, 15)
        with patch("app.api.routes.dashboard.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            f = _period_fraction("quarterly", cur_year=2025, cur_qi=1)
        assert f == 1.0
