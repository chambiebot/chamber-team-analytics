"""Tests for comparison module."""

import pytest
from chamber_teams.usage_analyzer import UsageAnalyzer
from chamber_teams.comparison import TeamComparison


def test_compare_teams():
    """Test team comparison."""
    analyzer = UsageAnalyzer()
    
    # Team A: efficient
    analyzer.add_usage("team-a", "user1", "A100", 10.0, utilization_pct=90.0)
    analyzer.add_usage("team-a", "user2", "A100", 5.0, utilization_pct=85.0)
    
    # Team B: less efficient
    analyzer.add_usage("team-b", "user3", "A100", 12.0, utilization_pct=50.0)
    analyzer.add_usage("team-b", "user4", "A100", 8.0, utilization_pct=45.0)
    
    all_metrics = analyzer.analyze_all_teams()
    comparison = TeamComparison()
    result = comparison.compare(all_metrics)
    
    assert len(result.teams) == 2
    assert "team-a" in result.teams
    assert "team-b" in result.teams
    assert result.winner == "team-a"  # More efficient


def test_rankings():
    """Test ranking calculation."""
    analyzer = UsageAnalyzer()
    
    # Three teams with different efficiency
    analyzer.add_usage("team-a", "u1", "A100", 10.0, utilization_pct=90.0)
    analyzer.add_usage("team-b", "u2", "A100", 10.0, utilization_pct=70.0)
    analyzer.add_usage("team-c", "u3", "A100", 10.0, utilization_pct=50.0)
    
    all_metrics = analyzer.analyze_all_teams()
    comparison = TeamComparison()
    result = comparison.compare(all_metrics)
    
    # Check efficiency rankings
    rankings = result.rankings["efficiency_score"]
    team_a_rank = rankings[result.teams.index("team-a")]
    team_c_rank = rankings[result.teams.index("team-c")]
    
    assert team_a_rank < team_c_rank  # Lower rank number = better


def test_compare_two():
    """Test detailed two-team comparison."""
    analyzer = UsageAnalyzer()
    
    analyzer.add_usage("team-a", "u1", "A100", 10.0, utilization_pct=80.0)
    analyzer.add_usage("team-b", "u2", "A100", 15.0, utilization_pct=60.0)
    
    all_metrics = analyzer.analyze_all_teams()
    comparison = TeamComparison()
    
    text = comparison.compare_two("team-a", "team-b", all_metrics)
    
    assert "team-a" in text
    assert "team-b" in text
    assert "GPU Hours" in text
    assert "Winner" in text
