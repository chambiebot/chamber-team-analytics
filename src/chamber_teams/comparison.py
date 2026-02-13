"""Team comparison utilities - side-by-side metrics and rankings."""

from dataclasses import dataclass
from typing import Dict, List, Optional
from .usage_analyzer import TeamMetrics


@dataclass
class ComparisonResult:
    """Side-by-side comparison of teams."""
    teams: List[str]
    metrics: Dict[str, List[float]]  # metric_name -> [team1_value, team2_value, ...]
    rankings: Dict[str, List[int]]  # metric_name -> [team1_rank, team2_rank, ...]
    winner: str  # Best overall team
    summary: str


class TeamComparison:
    """Compare teams side-by-side across multiple metrics."""
    
    METRIC_WEIGHTS = {
        "efficiency_score": 0.35,
        "cost_efficiency": 0.25,  # Derived: cost per GPU hour utilized
        "utilization": 0.20,
        "waste_reduction": 0.20,  # Derived: 100 - (waste% * 100)
    }
    
    def compare(
        self,
        team_metrics: Dict[str, TeamMetrics],
        metric_keys: Optional[List[str]] = None,
    ) -> ComparisonResult:
        """
        Compare teams across specified metrics.
        
        Args:
            team_metrics: Dict of team_name -> TeamMetrics
            metric_keys: Specific metrics to compare. If None, uses all.
            
        Returns:
            ComparisonResult with side-by-side data
        """
        if not team_metrics:
            return ComparisonResult(
                teams=[],
                metrics={},
                rankings={},
                winner="",
                summary="No teams to compare",
            )
        
        teams = list(team_metrics.keys())
        
        # Extract metrics
        metrics = {
            "total_gpu_hours": [team_metrics[t].total_gpu_hours for t in teams],
            "total_cost": [team_metrics[t].total_cost for t in teams],
            "avg_utilization": [team_metrics[t].avg_utilization for t in teams],
            "efficiency_score": [team_metrics[t].efficiency_score for t in teams],
            "unique_users": [float(team_metrics[t].unique_users) for t in teams],
            "cost_per_user": [team_metrics[t].cost_per_user for t in teams],
            "waste_hours": [team_metrics[t].waste_hours for t in teams],
            "waste_cost": [team_metrics[t].waste_cost for t in teams],
        }
        
        # Derived metrics
        metrics["cost_per_gpu_hour"] = [
            team_metrics[t].total_cost / team_metrics[t].total_gpu_hours
            if team_metrics[t].total_gpu_hours > 0 else 0
            for t in teams
        ]
        
        metrics["waste_percentage"] = [
            (team_metrics[t].waste_hours / team_metrics[t].total_gpu_hours * 100)
            if team_metrics[t].total_gpu_hours > 0 else 0
            for t in teams
        ]
        
        # Filter to requested metrics if specified
        if metric_keys:
            metrics = {k: v for k, v in metrics.items() if k in metric_keys}
        
        # Calculate rankings (1 = best)
        rankings = {}
        for metric, values in metrics.items():
            # Higher is better for most metrics except cost and waste
            reverse = metric not in ["total_cost", "cost_per_user", "cost_per_gpu_hour", 
                                     "waste_hours", "waste_cost", "waste_percentage"]
            
            sorted_indices = sorted(
                range(len(values)),
                key=lambda i: values[i],
                reverse=reverse
            )
            
            rankings[metric] = [0] * len(values)
            for rank, idx in enumerate(sorted_indices, 1):
                rankings[metric][idx] = rank
        
        # Determine overall winner using weighted scoring
        winner = self._calculate_overall_winner(teams, team_metrics)
        
        # Generate summary
        summary = self._generate_summary(teams, team_metrics, rankings)
        
        return ComparisonResult(
            teams=teams,
            metrics=metrics,
            rankings=rankings,
            winner=winner,
            summary=summary,
        )
    
    def compare_two(
        self,
        team1: str,
        team2: str,
        team_metrics: Dict[str, TeamMetrics],
    ) -> str:
        """
        Generate a detailed text comparison between two teams.
        
        Returns:
            Formatted comparison string
        """
        if team1 not in team_metrics or team2 not in team_metrics:
            return "One or both teams not found"
        
        m1 = team_metrics[team1]
        m2 = team_metrics[team2]
        
        lines = [
            f"## {team1} vs {team2}",
            "",
            "### GPU Hours",
            f"  {team1}: {m1.total_gpu_hours:.1f}h",
            f"  {team2}: {m2.total_gpu_hours:.1f}h",
            f"  Δ: {abs(m1.total_gpu_hours - m2.total_gpu_hours):.1f}h",
            "",
            "### Total Cost",
            f"  {team1}: ${m1.total_cost:.2f}",
            f"  {team2}: ${m2.total_cost:.2f}",
            f"  Δ: ${abs(m1.total_cost - m2.total_cost):.2f}",
            "",
            "### Efficiency Score",
            f"  {team1}: {m1.efficiency_score:.1f}/100",
            f"  {team2}: {m2.efficiency_score:.1f}/100",
            "",
            "### Utilization",
            f"  {team1}: {m1.avg_utilization:.1f}%",
            f"  {team2}: {m2.avg_utilization:.1f}%",
            "",
            "### Waste",
            f"  {team1}: {m1.waste_hours:.1f}h (${m1.waste_cost:.2f})",
            f"  {team2}: {m2.waste_hours:.1f}h (${m2.waste_cost:.2f})",
            "",
        ]
        
        # Determine winner
        if m1.efficiency_score > m2.efficiency_score:
            winner = team1
            diff = m1.efficiency_score - m2.efficiency_score
        else:
            winner = team2
            diff = m2.efficiency_score - m1.efficiency_score
        
        lines.append(f"**Winner: {winner}** (+{diff:.1f} efficiency points)")
        
        return "\n".join(lines)
    
    def _calculate_overall_winner(
        self,
        teams: List[str],
        team_metrics: Dict[str, TeamMetrics],
    ) -> str:
        """Calculate overall winner using weighted scoring."""
        scores = {}
        
        for team in teams:
            m = team_metrics[team]
            
            # Normalize and weight each metric
            score = 0.0
            
            # Efficiency score (0-100)
            score += (m.efficiency_score / 100) * self.METRIC_WEIGHTS["efficiency_score"]
            
            # Utilization (0-100)
            score += (m.avg_utilization / 100) * self.METRIC_WEIGHTS["utilization"]
            
            # Waste reduction (inverse of waste percentage)
            waste_pct = (m.waste_hours / m.total_gpu_hours * 100) if m.total_gpu_hours > 0 else 0
            waste_reduction = max(0, 100 - waste_pct) / 100
            score += waste_reduction * self.METRIC_WEIGHTS["waste_reduction"]
            
            # Cost efficiency (inverse of cost per GPU hour, normalized)
            # Lower cost per hour = higher score
            cost_per_hour = m.total_cost / m.total_gpu_hours if m.total_gpu_hours > 0 else float('inf')
            if cost_per_hour > 0 and cost_per_hour != float('inf'):
                cost_efficiency = 1.0 / (1.0 + cost_per_hour)  # Normalize to 0-1
                score += cost_efficiency * self.METRIC_WEIGHTS["cost_efficiency"]
            
            scores[team] = score
        
        return max(scores.items(), key=lambda x: x[1])[0]
    
    def _generate_summary(
        self,
        teams: List[str],
        team_metrics: Dict[str, TeamMetrics],
        rankings: Dict[str, List[int]],
    ) -> str:
        """Generate a text summary of the comparison."""
        lines = [f"Comparing {len(teams)} teams:"]
        
        for i, team in enumerate(teams):
            m = team_metrics[team]
            lines.append(
                f"  {team}: {m.total_gpu_hours:.1f}h, ${m.total_cost:.2f}, "
                f"{m.efficiency_score:.1f}/100 efficiency"
            )
        
        # Find best in key categories
        efficiency_leader = teams[rankings["efficiency_score"].index(1)]
        cost_leader = teams[rankings["total_cost"].index(len(teams))]  # Lowest cost = highest rank
        
        lines.append("")
        lines.append(f"Efficiency leader: {efficiency_leader}")
        lines.append(f"Most cost-effective: {cost_leader}")
        
        return "\n".join(lines)
