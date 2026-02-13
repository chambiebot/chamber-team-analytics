"""Tests for quotas module."""

import pytest
from chamber_teams.quotas import QuotaManager, QuotaPeriod, AlertLevel


def test_set_quota():
    """Test setting team quotas."""
    manager = QuotaManager()
    
    manager.set_quota(
        team="ml-team",
        period=QuotaPeriod.MONTHLY,
        max_gpu_hours=1000.0,
        max_cost=2500.0,
    )
    
    assert "ml-team" in manager.quotas
    assert manager.quotas["ml-team"].max_gpu_hours == 1000.0


def test_quota_status():
    """Test quota status tracking."""
    manager = QuotaManager()
    
    manager.set_quota("team", QuotaPeriod.MONTHLY, max_gpu_hours=100.0)
    manager.update_usage("team", gpu_hours=75.0, cost=150.0)
    
    status = manager.get_status("team")
    
    assert status.team == "team"
    assert status.current_gpu_hours == 75.0
    assert status.usage_pct == 75.0
    assert status.hours_remaining == 25.0


def test_alert_levels():
    """Test quota alert levels."""
    manager = QuotaManager()
    
    manager.set_quota(
        "team",
        QuotaPeriod.MONTHLY,
        max_gpu_hours=100.0,
        soft_limit_pct=80.0,
        hard_limit_pct=100.0,
    )
    
    # Below soft limit - INFO
    manager.update_usage("team", 70.0, 140.0)
    status = manager.get_status("team")
    assert status.alert_level == AlertLevel.INFO
    
    # At soft limit - WARNING
    manager.update_usage("team", 85.0, 170.0)
    status = manager.get_status("team")
    assert status.alert_level == AlertLevel.WARNING
    
    # Exceeded - CRITICAL
    manager.update_usage("team", 110.0, 220.0)
    status = manager.get_status("team")
    assert status.alert_level == AlertLevel.CRITICAL
    assert status.is_exceeded


def test_can_allocate():
    """Test allocation checking."""
    manager = QuotaManager()
    
    manager.set_quota("team", QuotaPeriod.MONTHLY, max_gpu_hours=100.0)
    manager.update_usage("team", 80.0, 160.0)
    
    # Can allocate within quota
    can_allocate, reason = manager.can_allocate("team", 10.0, 20.0)
    assert can_allocate
    
    # Cannot allocate over quota
    can_allocate, reason = manager.can_allocate("team", 30.0, 60.0)
    assert not can_allocate
    assert "exceed" in reason.lower()


def test_forecast():
    """Test usage forecasting."""
    manager = QuotaManager()
    
    manager.set_quota("team", QuotaPeriod.MONTHLY, max_gpu_hours=1000.0)
    manager.update_usage("team", 300.0, 600.0)
    
    # 20 days remaining
    forecast = manager.get_team_forecast("team", days_remaining=20)
    
    assert forecast["projected_hours"] > 300.0
    assert "will_exceed" in forecast
