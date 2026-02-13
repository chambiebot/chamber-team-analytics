"""Tests for usage_analyzer module."""

import pytest
from datetime import datetime, timedelta
from chamber_teams.usage_analyzer import UsageAnalyzer, GPUUsage, TeamMetrics


def test_add_usage():
    """Test adding usage records."""
    analyzer = UsageAnalyzer()
    
    analyzer.add_usage(
        team="ml-team",
        user="alice",
        gpu_type="A100",
        hours=10.0,
        utilization_pct=85.0,
    )
    
    assert len(analyzer.usage_records) == 1
    assert analyzer.usage_records[0].team == "ml-team"
    assert analyzer.usage_records[0].hours == 10.0


def test_analyze_team():
    """Test team usage analysis."""
    analyzer = UsageAnalyzer()
    
    # Add multiple records
    analyzer.add_usage("ml-team", "alice", "A100", 10.0, utilization_pct=85.0)
    analyzer.add_usage("ml-team", "bob", "A100", 5.0, utilization_pct=90.0)
    analyzer.add_usage("ml-team", "alice", "V100", 3.0, utilization_pct=15.0)  # Low util
    
    metrics = analyzer.analyze_team("ml-team")
    
    assert metrics.team == "ml-team"
    assert metrics.total_gpu_hours == 18.0
    assert metrics.unique_users == 2
    assert metrics.total_sessions == 3
    assert metrics.waste_hours == 3.0  # The 15% utilization session


def test_efficiency_score():
    """Test efficiency score calculation."""
    analyzer = UsageAnalyzer()
    
    # High efficiency team
    analyzer.add_usage("efficient", "user1", "A100", 10.0, 
                      utilization_pct=90.0, memory_used_gb=70.0, memory_total_gb=80.0)
    
    # Low efficiency team
    analyzer.add_usage("inefficient", "user2", "A100", 10.0,
                      utilization_pct=30.0, memory_used_gb=20.0, memory_total_gb=80.0)
    
    efficient_metrics = analyzer.analyze_team("efficient")
    inefficient_metrics = analyzer.analyze_team("inefficient")
    
    assert efficient_metrics.efficiency_score > 80
    assert inefficient_metrics.efficiency_score < 40
    assert efficient_metrics.efficiency_score > inefficient_metrics.efficiency_score


def test_date_filtering():
    """Test filtering by date range."""
    analyzer = UsageAnalyzer()
    
    now = datetime.now()
    yesterday = now - timedelta(days=1)
    last_week = now - timedelta(days=7)
    
    analyzer.add_usage("team", "user1", "A100", 5.0, timestamp=last_week)
    analyzer.add_usage("team", "user2", "A100", 10.0, timestamp=yesterday)
    analyzer.add_usage("team", "user3", "A100", 3.0, timestamp=now)
    
    # Filter to last 3 days
    recent_metrics = analyzer.analyze_team("team", start_date=now - timedelta(days=3))
    assert recent_metrics.total_gpu_hours == 13.0  # yesterday + now
    
    # All time
    all_metrics = analyzer.analyze_team("team")
    assert all_metrics.total_gpu_hours == 18.0


def test_breakdown():
    """Test usage breakdown by user and GPU type."""
    analyzer = UsageAnalyzer()
    
    analyzer.add_usage("team", "alice", "A100", 10.0)
    analyzer.add_usage("team", "alice", "V100", 5.0)
    analyzer.add_usage("team", "bob", "A100", 8.0)
    
    breakdown = analyzer.get_team_breakdown("team")
    
    assert "alice" in breakdown["by_user"]
    assert breakdown["by_user"]["alice"]["hours"] == 15.0
    
    assert "A100" in breakdown["by_gpu_type"]
    assert breakdown["by_gpu_type"]["A100"]["hours"] == 18.0
