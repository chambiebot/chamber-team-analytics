"""Demo script showing Chamber Team Analytics features."""

from datetime import datetime, timedelta
from chamber_teams import (
    UsageAnalyzer,
    TeamComparison,
    QuotaManager,
    RecommendationEngine,
    Leaderboard,
)
from chamber_teams.quotas import QuotaPeriod
from chamber_teams.leaderboard import LeaderboardCategory


def main():
    print("🚀 Chamber Team Analytics Demo\n")
    
    # Initialize components
    analyzer = UsageAnalyzer()
    
    # Simulate usage data for 3 teams
    print("📊 Adding usage data for 3 teams...\n")
    
    # ML Team - efficient usage
    analyzer.add_usage("ml-team", "alice", "A100", 20.0, utilization_pct=90.0, 
                      memory_used_gb=70.0, memory_total_gb=80.0)
    analyzer.add_usage("ml-team", "bob", "A100", 15.0, utilization_pct=85.0,
                      memory_used_gb=65.0, memory_total_gb=80.0)
    analyzer.add_usage("ml-team", "charlie", "V100", 10.0, utilization_pct=88.0)
    
    # Data Team - mixed efficiency
    analyzer.add_usage("data-team", "david", "A100", 25.0, utilization_pct=70.0,
                      memory_used_gb=50.0, memory_total_gb=80.0)
    analyzer.add_usage("data-team", "eve", "H100", 12.0, utilization_pct=65.0)
    analyzer.add_usage("data-team", "frank", "A100", 8.0, utilization_pct=15.0)  # Waste!
    
    # Research Team - needs improvement
    analyzer.add_usage("research-team", "grace", "A100", 30.0, utilization_pct=45.0)
    analyzer.add_usage("research-team", "henry", "V100", 20.0, utilization_pct=40.0)
    analyzer.add_usage("research-team", "iris", "A100", 5.0, utilization_pct=10.0)  # High waste
    
    # === Usage Analysis ===
    print("=" * 60)
    print("📈 TEAM USAGE ANALYSIS")
    print("=" * 60 + "\n")
    
    for team in ["ml-team", "data-team", "research-team"]:
        metrics = analyzer.analyze_team(team)
        print(f"**{team.upper()}**")
        print(f"  GPU Hours: {metrics.total_gpu_hours:.1f}h")
        print(f"  Total Cost: ${metrics.total_cost:.2f}")
        print(f"  Avg Utilization: {metrics.avg_utilization:.1f}%")
        print(f"  Efficiency Score: {metrics.efficiency_score:.1f}/100")
        print(f"  Unique Users: {metrics.unique_users}")
        print(f"  Waste: {metrics.waste_hours:.1f}h (${metrics.waste_cost:.2f})")
        print()
    
    # === Team Comparison ===
    print("=" * 60)
    print("🤝 TEAM COMPARISON")
    print("=" * 60 + "\n")
    
    all_metrics = analyzer.analyze_all_teams()
    comparison = TeamComparison()
    result = comparison.compare(all_metrics)
    
    print(result.summary)
    print(f"\n🏆 Overall Winner: **{result.winner}**\n")
    
    # Detailed two-team comparison
    print("Detailed comparison: ml-team vs research-team")
    print("-" * 60)
    comp_text = comparison.compare_two("ml-team", "research-team", all_metrics)
    print(comp_text)
    
    # === Leaderboard ===
    print("\n" + "=" * 60)
    print("🏆 LEADERBOARD")
    print("=" * 60 + "\n")
    
    board = Leaderboard()
    entries = board.generate(all_metrics, LeaderboardCategory.OVERALL_EFFICIENCY)
    print(board.format_leaderboard(entries))
    
    # Show achievements
    print("\n🎖️  ACHIEVEMENTS EARNED\n")
    for team in ["ml-team", "data-team", "research-team"]:
        achievements = board.get_team_achievements(team)
        if achievements:
            print(f"{team}:")
            for ach in achievements:
                print(f"  {ach.emoji} {ach.title} - {ach.description}")
        else:
            print(f"{team}: No achievements yet")
    print()
    
    # === Quotas ===
    print("=" * 60)
    print("📈 QUOTA MANAGEMENT")
    print("=" * 60 + "\n")
    
    quota_manager = QuotaManager()
    
    # Set quotas for each team
    quota_manager.set_quota("ml-team", QuotaPeriod.MONTHLY, 
                           max_gpu_hours=100.0, max_cost=250.0)
    quota_manager.set_quota("data-team", QuotaPeriod.MONTHLY,
                           max_gpu_hours=100.0, max_cost=250.0)
    quota_manager.set_quota("research-team", QuotaPeriod.MONTHLY,
                           max_gpu_hours=100.0, max_cost=250.0)
    
    # Update usage
    for team in ["ml-team", "data-team", "research-team"]:
        metrics = analyzer.analyze_team(team)
        quota_manager.update_usage(team, metrics.total_gpu_hours, metrics.total_cost)
        
        status = quota_manager.get_status(team, days_remaining=20)
        print(f"**{team}**")
        print(f"  Usage: {status.current_gpu_hours:.1f}/{status.quota.max_gpu_hours}h "
              f"({status.usage_pct:.1f}%)")
        print(f"  Cost: ${status.current_cost:.2f}/${status.quota.max_cost}")
        print(f"  Status: {status.alert_level.value.upper()}")
        
        # Check alerts
        alerts = quota_manager.check_alerts(team)
        if alerts:
            for alert in alerts:
                print(f"  ⚠️  {alert.message}")
        print()
    
    # === Recommendations ===
    print("=" * 60)
    print("💡 OPTIMIZATION RECOMMENDATIONS")
    print("=" * 60 + "\n")
    
    rec_engine = RecommendationEngine()
    all_recs = rec_engine.analyze(all_metrics)
    
    print(f"Found {len(all_recs)} recommendations")
    print(f"Total potential monthly savings: ${sum(r.potential_savings for r in all_recs):.2f}\n")
    
    # Show top 3 recommendations
    for i, rec in enumerate(all_recs[:3], 1):
        print(f"{i}. [{rec.priority.value.upper()}] {rec.title}")
        print(f"   Team: {rec.team}")
        print(f"   Savings: ${rec.potential_savings:.2f}/month")
        print(f"   Actions:")
        for action in rec.action_items[:2]:
            print(f"     • {action}")
        print()
    
    print("\n✅ Demo complete! Check out the FastAPI server for the full REST API.")
    print("   Run: python -m chamber_teams.api")


if __name__ == "__main__":
    main()
