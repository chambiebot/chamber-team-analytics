"""Gamified team leaderboard - rank teams by efficiency and usage patterns."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional
from .usage_analyzer import TeamMetrics


class LeaderboardCategory(Enum):
    """Different leaderboard categories."""
    OVERALL_EFFICIENCY = "overall_efficiency"
    GPU_UTILIZATION = "gpu_utilization"
    COST_EFFICIENCY = "cost_efficiency"
    WASTE_REDUCTION = "waste_reduction"
    MEMORY_EFFICIENCY = "memory_efficiency"


@dataclass
class LeaderboardEntry:
    """Single team's position on leaderboard."""
    rank: int
    team: str
    score: float
    metric_value: float  # The actual metric (utilization %, cost, etc.)
    badge: str  # 🥇🥈🥉 or other emojis
    trend: str  # ↑ ↓ → (vs last period)
    stats: Dict[str, float]  # Additional stats for display


@dataclass
class Achievement:
    """Team achievement/milestone."""
    team: str
    title: str
    description: str
    emoji: str
    earned_at: datetime
    category: LeaderboardCategory


class Leaderboard:
    """Gamified leaderboard system for team GPU efficiency."""
    
    # Achievement thresholds
    ACHIEVEMENTS = {
        "efficiency_master": {
            "threshold": 90.0,
            "title": "Efficiency Master",
            "emoji": "🏆",
            "description": "Achieved 90%+ overall efficiency score",
        },
        "zero_waste": {
            "threshold": 5.0,  # <5% waste
            "title": "Zero Waste Champion",
            "emoji": "♻️",
            "description": "Kept waste under 5%",
        },
        "cost_optimizer": {
            "threshold": 2.0,  # <$2/GPU hour
            "title": "Cost Optimizer",
            "emoji": "💰",
            "description": "Excellent cost efficiency",
        },
        "high_utilization": {
            "threshold": 85.0,
            "title": "GPU Maximizer",
            "emoji": "⚡",
            "description": "Maintained 85%+ GPU utilization",
        },
        "consistent_performer": {
            "title": "Consistency King",
            "emoji": "👑",
            "description": "Top 3 for 3 consecutive periods",
        },
    }
    
    def __init__(self):
        self.history: Dict[str, List[LeaderboardEntry]] = {}  # category -> entries over time
        self.achievements: List[Achievement] = []
    
    def generate(
        self,
        team_metrics: Dict[str, TeamMetrics],
        category: LeaderboardCategory = LeaderboardCategory.OVERALL_EFFICIENCY,
    ) -> List[LeaderboardEntry]:
        """
        Generate leaderboard for specified category.
        
        Args:
            team_metrics: Dict of team_name -> TeamMetrics
            category: Which category to rank by
            
        Returns:
            List of LeaderboardEntry, sorted by rank
        """
        if not team_metrics:
            return []
        
        entries = []
        
        for team, metrics in team_metrics.items():
            score, metric_value = self._calculate_score(metrics, category)
            
            entry = LeaderboardEntry(
                rank=0,  # Will be set after sorting
                team=team,
                score=score,
                metric_value=metric_value,
                badge="",  # Will be set after sorting
                trend="→",  # Default, would need historical data
                stats=self._extract_stats(metrics, category),
            )
            
            entries.append(entry)
        
        # Sort by score (higher is better)
        entries.sort(key=lambda e: e.score, reverse=True)
        
        # Assign ranks and badges
        for i, entry in enumerate(entries, 1):
            entry.rank = i
            entry.badge = self._get_badge(i, len(entries))
        
        # Check for new achievements
        self._check_achievements(entries, team_metrics)
        
        # Store in history
        if category.value not in self.history:
            self.history[category.value] = []
        self.history[category.value].append(entries.copy())
        
        return entries
    
    def get_all_categories(
        self,
        team_metrics: Dict[str, TeamMetrics],
    ) -> Dict[LeaderboardCategory, List[LeaderboardEntry]]:
        """Generate leaderboards for all categories."""
        return {
            category: self.generate(team_metrics, category)
            for category in LeaderboardCategory
        }
    
    def get_team_achievements(self, team: str) -> List[Achievement]:
        """Get all achievements earned by a team."""
        return [a for a in self.achievements if a.team == team]
    
    def format_leaderboard(
        self,
        entries: List[LeaderboardEntry],
        category: LeaderboardCategory,
        top_n: Optional[int] = None,
    ) -> str:
        """
        Format leaderboard as text.
        
        Args:
            entries: Leaderboard entries
            category: Category being displayed
            top_n: Only show top N teams (None = all)
            
        Returns:
            Formatted string
        """
        if top_n:
            entries = entries[:top_n]
        
        lines = [
            f"# 🏆 {category.value.replace('_', ' ').title()} Leaderboard",
            "",
        ]
        
        for entry in entries:
            stats_str = self._format_stats(entry.stats, category)
            lines.append(
                f"{entry.badge} #{entry.rank} **{entry.team}** {entry.trend}"
            )
            lines.append(f"   Score: {entry.score:.1f} | {stats_str}")
            lines.append("")
        
        return "\n".join(lines)
    
    def format_team_card(
        self,
        team: str,
        all_leaderboards: Dict[LeaderboardCategory, List[LeaderboardEntry]],
    ) -> str:
        """Generate a summary card showing team's ranks across all categories."""
        lines = [
            f"## 📊 {team} Performance Card",
            "",
        ]
        
        for category, entries in all_leaderboards.items():
            team_entry = next((e for e in entries if e.team == team), None)
            if team_entry:
                lines.append(
                    f"**{category.value.replace('_', ' ').title()}:** "
                    f"{team_entry.badge} #{team_entry.rank}/{len(entries)} "
                    f"(Score: {team_entry.score:.1f})"
                )
        
        # Add achievements
        achievements = self.get_team_achievements(team)
        if achievements:
            lines.append("")
            lines.append("**Achievements:**")
            for ach in achievements:
                lines.append(f"  {ach.emoji} {ach.title} - {ach.description}")
        
        return "\n".join(lines)
    
    def _calculate_score(
        self,
        metrics: TeamMetrics,
        category: LeaderboardCategory,
    ) -> tuple[float, float]:
        """
        Calculate score for a team in a category.
        
        Returns:
            (score: float, metric_value: float)
            score is normalized 0-100 for ranking
            metric_value is the raw metric for display
        """
        if category == LeaderboardCategory.OVERALL_EFFICIENCY:
            return metrics.efficiency_score, metrics.efficiency_score
        
        elif category == LeaderboardCategory.GPU_UTILIZATION:
            return metrics.avg_utilization, metrics.avg_utilization
        
        elif category == LeaderboardCategory.COST_EFFICIENCY:
            # Lower cost per GPU hour is better, so invert
            if metrics.total_gpu_hours > 0:
                cost_per_hour = metrics.total_cost / metrics.total_gpu_hours
                # Normalize: assume $4/hr is poor, $1/hr is excellent
                score = max(0, min(100, (4.0 - cost_per_hour) / 3.0 * 100))
                return score, cost_per_hour
            return 0, 0
        
        elif category == LeaderboardCategory.WASTE_REDUCTION:
            # Lower waste is better
            if metrics.total_gpu_hours > 0:
                waste_pct = (metrics.waste_hours / metrics.total_gpu_hours) * 100
                score = max(0, 100 - waste_pct)
                return score, waste_pct
            return 100, 0
        
        elif category == LeaderboardCategory.MEMORY_EFFICIENCY:
            return metrics.avg_memory_efficiency, metrics.avg_memory_efficiency
        
        return 0, 0
    
    def _extract_stats(
        self,
        metrics: TeamMetrics,
        category: LeaderboardCategory,
    ) -> Dict[str, float]:
        """Extract relevant stats for display."""
        return {
            "gpu_hours": metrics.total_gpu_hours,
            "cost": metrics.total_cost,
            "utilization": metrics.avg_utilization,
            "efficiency": metrics.efficiency_score,
            "users": float(metrics.unique_users),
        }
    
    def _format_stats(
        self,
        stats: Dict[str, float],
        category: LeaderboardCategory,
    ) -> str:
        """Format stats for display."""
        return (
            f"{stats['gpu_hours']:.1f}h, "
            f"${stats['cost']:.2f}, "
            f"{stats['utilization']:.1f}% util, "
            f"{stats['users']:.0f} users"
        )
    
    def _get_badge(self, rank: int, total: int) -> str:
        """Get emoji badge for rank."""
        if rank == 1:
            return "🥇"
        elif rank == 2:
            return "🥈"
        elif rank == 3:
            return "🥉"
        elif rank <= total * 0.2:  # Top 20%
            return "⭐"
        elif rank <= total * 0.5:  # Top 50%
            return "✨"
        else:
            return "  "
    
    def _check_achievements(
        self,
        entries: List[LeaderboardEntry],
        team_metrics: Dict[str, TeamMetrics],
    ) -> None:
        """Check and award achievements."""
        now = datetime.now()
        
        for team, metrics in team_metrics.items():
            # Efficiency Master
            if metrics.efficiency_score >= self.ACHIEVEMENTS["efficiency_master"]["threshold"]:
                if not self._has_achievement(team, "Efficiency Master"):
                    ach = Achievement(
                        team=team,
                        title=self.ACHIEVEMENTS["efficiency_master"]["title"],
                        description=self.ACHIEVEMENTS["efficiency_master"]["description"],
                        emoji=self.ACHIEVEMENTS["efficiency_master"]["emoji"],
                        earned_at=now,
                        category=LeaderboardCategory.OVERALL_EFFICIENCY,
                    )
                    self.achievements.append(ach)
            
            # Zero Waste Champion
            if metrics.total_gpu_hours > 0:
                waste_pct = (metrics.waste_hours / metrics.total_gpu_hours) * 100
                if waste_pct < self.ACHIEVEMENTS["zero_waste"]["threshold"]:
                    if not self._has_achievement(team, "Zero Waste Champion"):
                        ach = Achievement(
                            team=team,
                            title=self.ACHIEVEMENTS["zero_waste"]["title"],
                            description=self.ACHIEVEMENTS["zero_waste"]["description"],
                            emoji=self.ACHIEVEMENTS["zero_waste"]["emoji"],
                            earned_at=now,
                            category=LeaderboardCategory.WASTE_REDUCTION,
                        )
                        self.achievements.append(ach)
            
            # High Utilization
            if metrics.avg_utilization >= self.ACHIEVEMENTS["high_utilization"]["threshold"]:
                if not self._has_achievement(team, "GPU Maximizer"):
                    ach = Achievement(
                        team=team,
                        title=self.ACHIEVEMENTS["high_utilization"]["title"],
                        description=self.ACHIEVEMENTS["high_utilization"]["description"],
                        emoji=self.ACHIEVEMENTS["high_utilization"]["emoji"],
                        earned_at=now,
                        category=LeaderboardCategory.GPU_UTILIZATION,
                    )
                    self.achievements.append(ach)
            
            # Cost Optimizer
            if metrics.total_gpu_hours > 0:
                cost_per_hour = metrics.total_cost / metrics.total_gpu_hours
                if cost_per_hour < self.ACHIEVEMENTS["cost_optimizer"]["threshold"]:
                    if not self._has_achievement(team, "Cost Optimizer"):
                        ach = Achievement(
                            team=team,
                            title=self.ACHIEVEMENTS["cost_optimizer"]["title"],
                            description=self.ACHIEVEMENTS["cost_optimizer"]["description"],
                            emoji=self.ACHIEVEMENTS["cost_optimizer"]["emoji"],
                            earned_at=now,
                            category=LeaderboardCategory.COST_EFFICIENCY,
                        )
                        self.achievements.append(ach)
    
    def _has_achievement(self, team: str, title: str) -> bool:
        """Check if team already has this achievement."""
        return any(
            a.team == team and a.title == title
            for a in self.achievements
        )
