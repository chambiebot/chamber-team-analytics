"""Team-level optimization recommendations based on usage patterns."""

from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Optional
from .usage_analyzer import TeamMetrics


class RecommendationType(Enum):
    """Types of optimization recommendations."""
    COST_REDUCTION = "cost_reduction"
    EFFICIENCY_IMPROVEMENT = "efficiency_improvement"
    RESOURCE_REALLOCATION = "resource_reallocation"
    TRAINING_NEEDED = "training_needed"
    QUOTA_ADJUSTMENT = "quota_adjustment"


class Priority(Enum):
    """Recommendation priority levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class Recommendation:
    """Single optimization recommendation."""
    team: str
    type: RecommendationType
    priority: Priority
    title: str
    description: str
    potential_savings: float  # $ per month
    potential_efficiency_gain: float  # % improvement
    action_items: List[str]
    estimated_effort: str  # "low", "medium", "high"


class RecommendationEngine:
    """Generate team-level optimization recommendations."""
    
    # Thresholds for recommendations
    THRESHOLDS = {
        "low_utilization": 50.0,  # % GPU utilization
        "high_waste": 15.0,  # % of hours wasted
        "high_cost_per_user": 500.0,  # $ per user per month
        "efficiency_gap": 20.0,  # % below best team
    }
    
    def __init__(self):
        self.recommendations: List[Recommendation] = []
    
    def analyze(
        self,
        team_metrics: Dict[str, TeamMetrics],
    ) -> List[Recommendation]:
        """
        Generate recommendations for all teams.
        
        Args:
            team_metrics: Dict of team_name -> TeamMetrics
            
        Returns:
            List of Recommendation objects, sorted by priority
        """
        self.recommendations = []
        
        if not team_metrics:
            return []
        
        # Calculate cross-team statistics
        best_efficiency = max(m.efficiency_score for m in team_metrics.values())
        avg_utilization = sum(m.avg_utilization for m in team_metrics.values()) / len(team_metrics)
        
        for team, metrics in team_metrics.items():
            # Check various conditions and generate recommendations
            self._check_low_utilization(team, metrics)
            self._check_high_waste(team, metrics)
            self._check_cost_efficiency(team, metrics)
            self._check_efficiency_gap(team, metrics, best_efficiency)
            self._check_resource_distribution(team, metrics)
        
        # Sort by priority
        priority_order = {
            Priority.URGENT: 0,
            Priority.HIGH: 1,
            Priority.MEDIUM: 2,
            Priority.LOW: 3,
        }
        
        self.recommendations.sort(key=lambda r: priority_order[r.priority])
        
        return self.recommendations
    
    def get_team_recommendations(
        self,
        team: str,
        team_metrics: Dict[str, TeamMetrics],
    ) -> List[Recommendation]:
        """Get recommendations for a specific team."""
        all_recs = self.analyze(team_metrics)
        return [r for r in all_recs if r.team == team]
    
    def _check_low_utilization(self, team: str, metrics: TeamMetrics) -> None:
        """Check for low GPU utilization."""
        if metrics.avg_utilization < self.THRESHOLDS["low_utilization"]:
            # Estimate savings if utilization improved to 70%
            current_cost = metrics.total_cost
            optimal_hours = metrics.total_gpu_hours * (metrics.avg_utilization / 70.0)
            potential_savings = current_cost * (1 - optimal_hours / metrics.total_gpu_hours)
            
            priority = Priority.HIGH if metrics.avg_utilization < 30 else Priority.MEDIUM
            
            rec = Recommendation(
                team=team,
                type=RecommendationType.EFFICIENCY_IMPROVEMENT,
                priority=priority,
                title=f"Low GPU Utilization: {metrics.avg_utilization:.1f}%",
                description=(
                    f"Team {team} is only utilizing {metrics.avg_utilization:.1f}% of allocated GPU resources. "
                    f"This represents significant waste and cost inefficiency."
                ),
                potential_savings=potential_savings * 4,  # Monthly estimate
                potential_efficiency_gain=70.0 - metrics.avg_utilization,
                action_items=[
                    "Review workload patterns and identify idle periods",
                    "Implement automatic shutdown for idle instances",
                    "Use spot instances or preemptible VMs for non-critical workloads",
                    "Train team on efficient GPU usage patterns",
                    "Consider smaller GPU types for less demanding tasks",
                ],
                estimated_effort="medium",
            )
            
            self.recommendations.append(rec)
    
    def _check_high_waste(self, team: str, metrics: TeamMetrics) -> None:
        """Check for high waste hours (<20% utilization)."""
        if metrics.total_gpu_hours == 0:
            return
        
        waste_pct = (metrics.waste_hours / metrics.total_gpu_hours) * 100
        
        if waste_pct > self.THRESHOLDS["high_waste"]:
            priority = Priority.URGENT if waste_pct > 30 else Priority.HIGH
            
            rec = Recommendation(
                team=team,
                type=RecommendationType.COST_REDUCTION,
                priority=priority,
                title=f"High Waste: {waste_pct:.1f}% of GPU time underutilized",
                description=(
                    f"Team {team} wasted {metrics.waste_hours:.1f} GPU hours "
                    f"(${metrics.waste_cost:.2f}) on sessions with <20% utilization."
                ),
                potential_savings=metrics.waste_cost * 4,  # Monthly estimate
                potential_efficiency_gain=waste_pct,
                action_items=[
                    "Set up idle timeout policies (auto-shutdown after 30min idle)",
                    "Implement usage monitoring dashboards for team visibility",
                    "Review and terminate forgotten/abandoned sessions",
                    "Add pre-allocation checks to ensure workload is GPU-ready",
                    "Consider requiring justification for large GPU requests",
                ],
                estimated_effort="low",
            )
            
            self.recommendations.append(rec)
    
    def _check_cost_efficiency(self, team: str, metrics: TeamMetrics) -> None:
        """Check cost per user efficiency."""
        if metrics.cost_per_user > self.THRESHOLDS["high_cost_per_user"]:
            # Suggest resource pooling or right-sizing
            potential_savings = (metrics.cost_per_user - self.THRESHOLDS["high_cost_per_user"]) * metrics.unique_users
            
            rec = Recommendation(
                team=team,
                type=RecommendationType.COST_REDUCTION,
                priority=Priority.MEDIUM,
                title=f"High Cost Per User: ${metrics.cost_per_user:.2f}",
                description=(
                    f"Team {team} is spending ${metrics.cost_per_user:.2f} per user, "
                    f"which is above optimal levels."
                ),
                potential_savings=potential_savings,
                potential_efficiency_gain=0.0,
                action_items=[
                    "Implement shared resource pools for common tasks",
                    "Review GPU type selection - may be over-provisioned",
                    "Encourage batch processing over interactive sessions",
                    "Set up development vs production tiers (smaller GPUs for dev)",
                    "Negotiate volume discounts or reserved instances",
                ],
                estimated_effort="medium",
            )
            
            self.recommendations.append(rec)
    
    def _check_efficiency_gap(
        self,
        team: str,
        metrics: TeamMetrics,
        best_efficiency: float,
    ) -> None:
        """Check gap between team efficiency and best team."""
        efficiency_gap = best_efficiency - metrics.efficiency_score
        
        if efficiency_gap > self.THRESHOLDS["efficiency_gap"]:
            priority = Priority.HIGH if efficiency_gap > 40 else Priority.MEDIUM
            
            # Estimate savings if gap closed by 50%
            potential_cost_reduction = metrics.total_cost * (efficiency_gap / 200)  # 50% of gap
            
            rec = Recommendation(
                team=team,
                type=RecommendationType.TRAINING_NEEDED,
                priority=priority,
                title=f"Efficiency Gap: {efficiency_gap:.1f} points below best team",
                description=(
                    f"Team {team} has an efficiency score of {metrics.efficiency_score:.1f}/100, "
                    f"compared to the best team at {best_efficiency:.1f}/100."
                ),
                potential_savings=potential_cost_reduction * 4,  # Monthly
                potential_efficiency_gain=efficiency_gap / 2,  # Conservative 50% improvement
                action_items=[
                    "Schedule efficiency training with best-performing team",
                    "Share best practices and workflows across teams",
                    "Review and adopt efficient tooling/frameworks",
                    "Implement peer code reviews for GPU optimization",
                    "Set team efficiency goals and track progress",
                ],
                estimated_effort="medium",
            )
            
            self.recommendations.append(rec)
    
    def _check_resource_distribution(self, team: str, metrics: TeamMetrics) -> None:
        """Check if resources are well-distributed across users."""
        # If one team has very few users but high costs, suggest redistribution
        if metrics.unique_users < 3 and metrics.total_cost > 1000:
            rec = Recommendation(
                team=team,
                type=RecommendationType.RESOURCE_REALLOCATION,
                priority=Priority.LOW,
                title=f"Small team with high GPU usage",
                description=(
                    f"Team {team} has only {metrics.unique_users} users but significant GPU costs. "
                    f"Consider if resources could be shared with other teams."
                ),
                potential_savings=0.0,  # Hard to quantify
                potential_efficiency_gain=0.0,
                action_items=[
                    "Review if team needs dedicated allocation",
                    "Consider shared resource pool for multiple small teams",
                    "Evaluate if workload justifies exclusive access",
                ],
                estimated_effort="high",
            )
            
            self.recommendations.append(rec)
    
    def generate_summary(
        self,
        team: str,
        recommendations: Optional[List[Recommendation]] = None,
    ) -> str:
        """Generate a text summary of recommendations for a team."""
        if recommendations is None:
            recommendations = [r for r in self.recommendations if r.team == team]
        
        if not recommendations:
            return f"No recommendations for team {team}. Great job! 🎉"
        
        lines = [f"## Recommendations for {team}", ""]
        
        total_savings = sum(r.potential_savings for r in recommendations)
        total_efficiency_gain = sum(r.potential_efficiency_gain for r in recommendations)
        
        lines.append(f"**Potential monthly savings:** ${total_savings:.2f}")
        lines.append(f"**Potential efficiency gain:** +{total_efficiency_gain:.1f}%")
        lines.append("")
        
        for i, rec in enumerate(recommendations, 1):
            lines.append(f"### {i}. {rec.title} [{rec.priority.value.upper()}]")
            lines.append(f"{rec.description}")
            lines.append("")
            lines.append("**Actions:**")
            for action in rec.action_items:
                lines.append(f"  - {action}")
            lines.append("")
        
        return "\n".join(lines)
