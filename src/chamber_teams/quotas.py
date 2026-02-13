"""Team quota management with overage alerts and enforcement."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional


class QuotaPeriod(Enum):
    """Time period for quota enforcement."""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"


class AlertLevel(Enum):
    """Quota alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class Quota:
    """Team quota definition."""
    team: str
    period: QuotaPeriod
    max_gpu_hours: Optional[float] = None
    max_cost: Optional[float] = None
    soft_limit_pct: float = 80.0  # Alert at this % of quota
    hard_limit_pct: float = 100.0  # Block at this % of quota
    rollover_unused: bool = False


@dataclass
class QuotaStatus:
    """Current quota usage status."""
    team: str
    quota: Quota
    current_gpu_hours: float
    current_cost: float
    hours_remaining: Optional[float]
    cost_remaining: Optional[float]
    usage_pct: float  # % of quota used
    alert_level: AlertLevel
    is_exceeded: bool
    days_remaining: int


@dataclass
class QuotaAlert:
    """Quota alert/notification."""
    team: str
    level: AlertLevel
    message: str
    timestamp: datetime
    usage_pct: float
    recommended_action: str


class QuotaManager:
    """Manage team quotas with alerts and enforcement."""
    
    def __init__(self):
        self.quotas: Dict[str, Quota] = {}
        self.usage_cache: Dict[str, Dict] = {}  # team -> {gpu_hours, cost}
        self.alerts: List[QuotaAlert] = []
    
    def set_quota(
        self,
        team: str,
        period: QuotaPeriod,
        max_gpu_hours: Optional[float] = None,
        max_cost: Optional[float] = None,
        soft_limit_pct: float = 80.0,
        hard_limit_pct: float = 100.0,
        rollover_unused: bool = False,
    ) -> None:
        """
        Set or update a team's quota.
        
        Args:
            team: Team name
            period: Quota period
            max_gpu_hours: Maximum GPU hours allowed (optional)
            max_cost: Maximum cost allowed (optional)
            soft_limit_pct: Alert threshold percentage
            hard_limit_pct: Hard block threshold percentage
            rollover_unused: Allow unused quota to roll over
        """
        if not max_gpu_hours and not max_cost:
            raise ValueError("Must specify either max_gpu_hours or max_cost")
        
        quota = Quota(
            team=team,
            period=period,
            max_gpu_hours=max_gpu_hours,
            max_cost=max_cost,
            soft_limit_pct=soft_limit_pct,
            hard_limit_pct=hard_limit_pct,
            rollover_unused=rollover_unused,
        )
        
        self.quotas[team] = quota
    
    def update_usage(
        self,
        team: str,
        gpu_hours: float,
        cost: float,
    ) -> None:
        """Update current usage for a team."""
        self.usage_cache[team] = {
            "gpu_hours": gpu_hours,
            "cost": cost,
            "updated_at": datetime.now(),
        }
    
    def get_status(self, team: str, days_remaining: int = 30) -> Optional[QuotaStatus]:
        """
        Get current quota status for a team.
        
        Args:
            team: Team name
            days_remaining: Days left in current period
            
        Returns:
            QuotaStatus or None if no quota set
        """
        if team not in self.quotas:
            return None
        
        quota = self.quotas[team]
        usage = self.usage_cache.get(team, {"gpu_hours": 0.0, "cost": 0.0})
        
        current_hours = usage["gpu_hours"]
        current_cost = usage["cost"]
        
        # Calculate usage percentage (use whichever limit is set)
        if quota.max_gpu_hours:
            usage_pct = (current_hours / quota.max_gpu_hours * 100) if quota.max_gpu_hours > 0 else 0
            hours_remaining = max(0, quota.max_gpu_hours - current_hours)
        else:
            usage_pct = 0
            hours_remaining = None
        
        if quota.max_cost:
            cost_usage_pct = (current_cost / quota.max_cost * 100) if quota.max_cost > 0 else 0
            usage_pct = max(usage_pct, cost_usage_pct)  # Use highest percentage
            cost_remaining = max(0, quota.max_cost - current_cost)
        else:
            cost_remaining = None
        
        # Determine alert level
        if usage_pct >= quota.hard_limit_pct:
            alert_level = AlertLevel.CRITICAL
        elif usage_pct >= quota.soft_limit_pct:
            alert_level = AlertLevel.WARNING
        else:
            alert_level = AlertLevel.INFO
        
        is_exceeded = usage_pct >= quota.hard_limit_pct
        
        return QuotaStatus(
            team=team,
            quota=quota,
            current_gpu_hours=current_hours,
            current_cost=current_cost,
            hours_remaining=hours_remaining,
            cost_remaining=cost_remaining,
            usage_pct=usage_pct,
            alert_level=alert_level,
            is_exceeded=is_exceeded,
            days_remaining=days_remaining,
        )
    
    def check_alerts(self, team: str) -> List[QuotaAlert]:
        """
        Check for quota alerts for a team.
        
        Returns:
            List of active alerts
        """
        status = self.get_status(team)
        if not status:
            return []
        
        alerts = []
        
        if status.alert_level == AlertLevel.CRITICAL:
            alert = QuotaAlert(
                team=team,
                level=AlertLevel.CRITICAL,
                message=f"🚨 QUOTA EXCEEDED: {team} has used {status.usage_pct:.1f}% of quota",
                timestamp=datetime.now(),
                usage_pct=status.usage_pct,
                recommended_action="Stop new GPU allocations immediately. Review usage and request quota increase if needed.",
            )
            alerts.append(alert)
        
        elif status.alert_level == AlertLevel.WARNING:
            alert = QuotaAlert(
                team=team,
                level=AlertLevel.WARNING,
                message=f"⚠️  QUOTA WARNING: {team} has used {status.usage_pct:.1f}% of quota",
                timestamp=datetime.now(),
                usage_pct=status.usage_pct,
                recommended_action=f"Review usage. {status.days_remaining} days remaining in period.",
            )
            alerts.append(alert)
        
        # Store for history
        self.alerts.extend(alerts)
        
        return alerts
    
    def get_all_statuses(self) -> Dict[str, QuotaStatus]:
        """Get quota status for all teams."""
        return {
            team: self.get_status(team)
            for team in self.quotas.keys()
        }
    
    def can_allocate(
        self,
        team: str,
        requested_hours: float,
        requested_cost: float,
    ) -> tuple[bool, str]:
        """
        Check if a team can allocate more GPU resources.
        
        Returns:
            (can_allocate: bool, reason: str)
        """
        status = self.get_status(team)
        
        if not status:
            return True, "No quota set"
        
        if status.is_exceeded:
            return False, f"Quota exceeded ({status.usage_pct:.1f}% used)"
        
        # Check if allocation would exceed quota
        quota = status.quota
        
        if quota.max_gpu_hours:
            projected_hours = status.current_gpu_hours + requested_hours
            if projected_hours > quota.max_gpu_hours:
                return False, f"Would exceed GPU hours quota ({projected_hours:.1f}/{quota.max_gpu_hours:.1f}h)"
        
        if quota.max_cost:
            projected_cost = status.current_cost + requested_cost
            if projected_cost > quota.max_cost:
                return False, f"Would exceed cost quota (${projected_cost:.2f}/${quota.max_cost:.2f})"
        
        return True, "OK"
    
    def get_team_forecast(
        self,
        team: str,
        days_remaining: int,
    ) -> Dict[str, float]:
        """
        Forecast if team will exceed quota based on current usage rate.
        
        Returns:
            Dict with projected_hours, projected_cost, projected_usage_pct
        """
        status = self.get_status(team, days_remaining)
        
        if not status or days_remaining <= 0:
            return {
                "projected_hours": 0.0,
                "projected_cost": 0.0,
                "projected_usage_pct": 0.0,
                "will_exceed": False,
            }
        
        # Calculate daily rate from usage cache
        usage = self.usage_cache.get(team, {})
        if "updated_at" not in usage:
            days_elapsed = 30 - days_remaining  # Assume 30-day period
        else:
            days_elapsed = max(1, 30 - days_remaining)
        
        daily_hours = status.current_gpu_hours / days_elapsed
        daily_cost = status.current_cost / days_elapsed
        
        # Project to end of period
        projected_hours = status.current_gpu_hours + (daily_hours * days_remaining)
        projected_cost = status.current_cost + (daily_cost * days_remaining)
        
        quota = status.quota
        if quota.max_gpu_hours:
            projected_usage_pct = (projected_hours / quota.max_gpu_hours * 100)
        elif quota.max_cost:
            projected_usage_pct = (projected_cost / quota.max_cost * 100)
        else:
            projected_usage_pct = 0.0
        
        will_exceed = projected_usage_pct >= quota.hard_limit_pct
        
        return {
            "projected_hours": projected_hours,
            "projected_cost": projected_cost,
            "projected_usage_pct": projected_usage_pct,
            "will_exceed": will_exceed,
        }
