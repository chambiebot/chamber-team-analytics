"""Tests for leaderboard module."""

import pytest
from chamber_teams.usage_analyzer import UsageAnalyzer
from chamber_teams.leaderboard import Leaderboard, LeaderboardCategory


def test_generate_leaderboard():
    """Test leaderboard generation."""
    analyzer = UsageAnalyzer()
    
    # Three teams with different efficiency
    analyzer.add_usage("team-a", "u1", "A100", 10.0, utilization_pct=90.0)
    analyzer.add_usage("team-b", "u2", "A100", 10.0, utilization_pct=70.0)
    analyzer.add_usage("team-c", "u3", "A100", 10.0, utilization_pct=50.0)
    
    all_metrics = analyzer.analyze_all_teams()
    board = Leaderboard()
    
    entries = board.generate(all_metrics, LeaderboardCategory.OVERALL_EFFICIENCY)
    
    assert len(entries) == 3
    assert entries[0].rank == 1
    assert entries[0].team == "team-a"  # Best efficiency
    assert entries[0].badge == "🥇"
    assert entries[2].rank == 3


def test_badges():
    """Test badge assignment."""
    analyzer = UsageAnalyzer()
    
    for i in range(10):
        analyzer.add_usage(f"team-{i}", f"user-{i}", "A100", 10.0, 
                         utilization_pct=90.0 - i * 5)
    
    all_metrics = analyzer.analyze_all_teams()
    board = Leaderboard()
    entries = board.generate(all_metrics)
    
    assert entries[0].badge == "🥇"
    assert entries[1].badge == "🥈"
    assert entries[2].badge == "🥉"
    # Others get ⭐ or ✨ based on position


def test_achievements():
    """Test achievement detection."""
    analyzer = UsageAnalyzer()
    
    # High efficiency team should get achievement
    analyzer.add_usage("efficient", "u1", "A100", 10.0, 
                      utilization_pct=95.0, memory_used_gb=75.0, memory_total_gb=80.0)
    
    all_metrics = analyzer.analyze_all_teams()
    board = Leaderboard()
    board.generate(all_metrics)
    
    achievements = board.get_team_achievements("efficient")
    
    assert len(achievements) > 0
    assert any("Efficiency" in a.title for a in achievements)


def test_all_categories():
    """Test multiple leaderboard categories."""
    analyzer = UsageAnalyzer()
    
    analyzer.add_usage("team-a", "u1", "A100", 10.0, utilization_pct=80.0)
    analyzer.add_usage("team-b", "u2", "H100", 15.0, utilization_pct=90.0)  # Higher cost
    
    all_metrics = analyzer.analyze_all_teams()
    board = Leaderboard()
    
    all_boards = board.get_all_categories(all_metrics)
    
    assert LeaderboardCategory.OVERALL_EFFICIENCY in all_boards
    assert LeaderboardCategory.COST_EFFICIENCY in all_boards
    assert LeaderboardCategory.GPU_UTILIZATION in all_boards
    
    # team-b should rank well in utilization but worse in cost
    util_board = all_boards[LeaderboardCategory.GPU_UTILIZATION]
    team_b_entry = next(e for e in util_board if e.team == "team-b")
    assert team_b_entry.rank == 1  # Best utilization


def test_team_card():
    """Test team performance card."""
    analyzer = UsageAnalyzer()
    
    analyzer.add_usage("my-team", "u1", "A100", 10.0, utilization_pct=85.0)
    analyzer.add_usage("other-team", "u2", "A100", 10.0, utilization_pct=70.0)
    
    all_metrics = analyzer.analyze_all_teams()
    board = Leaderboard()
    
    all_boards = board.get_all_categories(all_metrics)
    card = board.format_team_card("my-team", all_boards)
    
    assert "my-team" in card
    assert "Performance Card" in card
    assert "#1" in card or "#2" in card  # Should show ranks
