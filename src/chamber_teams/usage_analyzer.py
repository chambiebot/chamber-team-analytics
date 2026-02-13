"""GPU usage analysis by team - hours, cost, and efficiency metrics."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import statistics


@dataclass
class GPUUsage:
    """Individual GPU usage record."""
    team: str
    user: str
    gpu_type: str
    hours: float
    cost_per_hour: float
    timestamp: datetime
    utilization_pct: float  # 0-100
    memory_used_gb: float
    memory_total_gb: float


@dataclass
class TeamMetrics:
    """Aggregated team metrics."""
    team: str
    total_gpu_hours: float
    total_cost: float
    avg_utilization: float
    avg_memory_efficiency: float
    efficiency_score: float  # 0-100 composite score
    unique_users: int
    peak_concurrent_gpus: int
    total_sessions: int
    cost_per_user: float
    waste_hours: float  # Hours with <20% utilization
    waste_cost: float


class UsageAnalyzer:
    """Analyze GPU usage patterns and costs by team."""
    
    def __init__(self, cost_rates: Optional[Dict[str, float]] = None):
        """
        Initialize analyzer.
        
        Args:
            cost_rates: GPU type -> $/hour mapping. Defaults to standard rates.
        """
        self.cost_rates = cost_rates or {
            "A100": 2.50,
            "H100": 4.00,
            "V100": 1.50,
            "A6000": 1.20,
            "RTX4090": 0.80,
        }
        self.usage_records: List[GPUUsage] = []
    
    def add_usage(
        self,
        team: str,
        user: str,
        gpu_type: str,
        hours: float,
        timestamp: Optional[datetime] = None,
        utilization_pct: float = 100.0,
        memory_used_gb: float = 0.0,
        memory_total_gb: float = 80.0,
    ) -> None:
        """Add a GPU usage record."""
        cost_per_hour = self.cost_rates.get(gpu_type, 2.0)
        
        record = GPUUsage(
            team=team,
            user=user,
            gpu_type=gpu_type,
            hours=hours,
            cost_per_hour=cost_per_hour,
            timestamp=timestamp or datetime.now(),
            utilization_pct=utilization_pct,
            memory_used_gb=memory_used_gb,
            memory_total_gb=memory_total_gb,
        )
        self.usage_records.append(record)
    
    def analyze_team(
        self,
        team: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> TeamMetrics:
        """
        Analyze usage for a specific team.
        
        Args:
            team: Team name
            start_date: Filter start (inclusive)
            end_date: Filter end (inclusive)
            
        Returns:
            TeamMetrics with aggregated data
        """
        # Filter records
        records = [r for r in self.usage_records if r.team == team]
        
        if start_date:
            records = [r for r in records if r.timestamp >= start_date]
        if end_date:
            records = [r for r in records if r.timestamp <= end_date]
        
        if not records:
            return TeamMetrics(
                team=team,
                total_gpu_hours=0.0,
                total_cost=0.0,
                avg_utilization=0.0,
                avg_memory_efficiency=0.0,
                efficiency_score=0.0,
                unique_users=0,
                peak_concurrent_gpus=0,
                total_sessions=len(records),
                cost_per_user=0.0,
                waste_hours=0.0,
                waste_cost=0.0,
            )
        
        # Calculate metrics
        total_hours = sum(r.hours for r in records)
        total_cost = sum(r.hours * r.cost_per_hour for r in records)
        
        utilizations = [r.utilization_pct for r in records]
        avg_utilization = statistics.mean(utilizations)
        
        memory_efficiencies = [
            (r.memory_used_gb / r.memory_total_gb * 100) if r.memory_total_gb > 0 else 0
            for r in records
        ]
        avg_memory_efficiency = statistics.mean(memory_efficiencies) if memory_efficiencies else 0
        
        # Efficiency score: weighted combination of utilization and memory efficiency
        efficiency_score = (avg_utilization * 0.7) + (avg_memory_efficiency * 0.3)
        
        unique_users = len(set(r.user for r in records))
        cost_per_user = total_cost / unique_users if unique_users > 0 else 0.0
        
        # Waste calculation: sessions with <20% utilization
        waste_records = [r for r in records if r.utilization_pct < 20.0]
        waste_hours = sum(r.hours for r in waste_records)
        waste_cost = sum(r.hours * r.cost_per_hour for r in waste_records)
        
        # Peak concurrent GPUs (simplified - by hour buckets)
        peak_concurrent = self._calculate_peak_concurrent(records)
        
        return TeamMetrics(
            team=team,
            total_gpu_hours=total_hours,
            total_cost=total_cost,
            avg_utilization=avg_utilization,
            avg_memory_efficiency=avg_memory_efficiency,
            efficiency_score=efficiency_score,
            unique_users=unique_users,
            peak_concurrent_gpus=peak_concurrent,
            total_sessions=len(records),
            cost_per_user=cost_per_user,
            waste_hours=waste_hours,
            waste_cost=waste_cost,
        )
    
    def analyze_all_teams(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, TeamMetrics]:
        """Analyze all teams and return metrics dict."""
        teams = set(r.team for r in self.usage_records)
        return {
            team: self.analyze_team(team, start_date, end_date)
            for team in teams
        }
    
    def get_team_breakdown(
        self,
        team: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, Dict[str, float]]:
        """
        Get detailed breakdown for a team.
        
        Returns:
            Dict with 'by_user', 'by_gpu_type', 'by_date' breakdowns
        """
        records = [r for r in self.usage_records if r.team == team]
        
        if start_date:
            records = [r for r in records if r.timestamp >= start_date]
        if end_date:
            records = [r for r in records if r.timestamp <= end_date]
        
        # By user
        by_user = {}
        for r in records:
            if r.user not in by_user:
                by_user[r.user] = {"hours": 0.0, "cost": 0.0}
            by_user[r.user]["hours"] += r.hours
            by_user[r.user]["cost"] += r.hours * r.cost_per_hour
        
        # By GPU type
        by_gpu = {}
        for r in records:
            if r.gpu_type not in by_gpu:
                by_gpu[r.gpu_type] = {"hours": 0.0, "cost": 0.0}
            by_gpu[r.gpu_type]["hours"] += r.hours
            by_gpu[r.gpu_type]["cost"] += r.hours * r.cost_per_hour
        
        # By date
        by_date = {}
        for r in records:
            date_key = r.timestamp.strftime("%Y-%m-%d")
            if date_key not in by_date:
                by_date[date_key] = {"hours": 0.0, "cost": 0.0}
            by_date[date_key]["hours"] += r.hours
            by_date[date_key]["cost"] += r.hours * r.cost_per_hour
        
        return {
            "by_user": by_user,
            "by_gpu_type": by_gpu,
            "by_date": by_date,
        }
    
    def _calculate_peak_concurrent(self, records: List[GPUUsage]) -> int:
        """Calculate peak concurrent GPU usage (simplified)."""
        # Group by hour and count
        hour_counts = {}
        for r in records:
            hour_key = r.timestamp.replace(minute=0, second=0, microsecond=0)
            hour_counts[hour_key] = hour_counts.get(hour_key, 0) + 1
        
        return max(hour_counts.values()) if hour_counts else 0
