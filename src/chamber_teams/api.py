"""FastAPI REST API for Chamber team analytics."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from .usage_analyzer import UsageAnalyzer, TeamMetrics
from .comparison import TeamComparison, ComparisonResult
from .quotas import QuotaManager, QuotaPeriod, QuotaStatus, QuotaAlert
from .recommendations import RecommendationEngine, Recommendation
from .leaderboard import Leaderboard, LeaderboardCategory, LeaderboardEntry, Achievement


# Pydantic models for API requests/responses
class UsageRecord(BaseModel):
    """GPU usage record input."""
    team: str
    user: str
    gpu_type: str
    hours: float
    utilization_pct: float = 100.0
    memory_used_gb: float = 0.0
    memory_total_gb: float = 80.0
    timestamp: Optional[datetime] = None


class QuotaCreate(BaseModel):
    """Create/update quota request."""
    team: str
    period: QuotaPeriod
    max_gpu_hours: Optional[float] = None
    max_cost: Optional[float] = None
    soft_limit_pct: float = 80.0
    hard_limit_pct: float = 100.0
    rollover_unused: bool = False


class AllocationRequest(BaseModel):
    """GPU allocation check request."""
    team: str
    requested_hours: float
    requested_cost: float


# Initialize components
app = FastAPI(
    title="Chamber Team Analytics API",
    description="Team-level GPU usage analytics, quotas, and optimization",
    version="0.1.0",
)

analyzer = UsageAnalyzer()
comparison = TeamComparison()
quota_manager = QuotaManager()
recommendation_engine = RecommendationEngine()
leaderboard = Leaderboard()


# ===== Usage Analytics Endpoints =====

@app.post("/usage/add")
def add_usage(record: UsageRecord):
    """Add a GPU usage record."""
    analyzer.add_usage(
        team=record.team,
        user=record.user,
        gpu_type=record.gpu_type,
        hours=record.hours,
        timestamp=record.timestamp,
        utilization_pct=record.utilization_pct,
        memory_used_gb=record.memory_used_gb,
        memory_total_gb=record.memory_total_gb,
    )
    return {"status": "ok", "message": "Usage recorded"}


@app.get("/usage/team/{team}", response_model=Dict)
def get_team_usage(
    team: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
):
    """Get usage metrics for a team."""
    metrics = analyzer.analyze_team(team, start_date, end_date)
    
    # Convert to dict
    return {
        "team": metrics.team,
        "total_gpu_hours": metrics.total_gpu_hours,
        "total_cost": metrics.total_cost,
        "avg_utilization": metrics.avg_utilization,
        "avg_memory_efficiency": metrics.avg_memory_efficiency,
        "efficiency_score": metrics.efficiency_score,
        "unique_users": metrics.unique_users,
        "peak_concurrent_gpus": metrics.peak_concurrent_gpus,
        "total_sessions": metrics.total_sessions,
        "cost_per_user": metrics.cost_per_user,
        "waste_hours": metrics.waste_hours,
        "waste_cost": metrics.waste_cost,
    }


@app.get("/usage/all")
def get_all_usage(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
):
    """Get usage metrics for all teams."""
    all_metrics = analyzer.analyze_all_teams(start_date, end_date)
    
    return {
        team: {
            "total_gpu_hours": m.total_gpu_hours,
            "total_cost": m.total_cost,
            "efficiency_score": m.efficiency_score,
            "avg_utilization": m.avg_utilization,
            "unique_users": m.unique_users,
        }
        for team, m in all_metrics.items()
    }


@app.get("/usage/team/{team}/breakdown")
def get_team_breakdown(
    team: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
):
    """Get detailed breakdown of team usage."""
    breakdown = analyzer.get_team_breakdown(team, start_date, end_date)
    return breakdown


# ===== Comparison Endpoints =====

@app.get("/compare")
def compare_teams(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
):
    """Compare all teams."""
    all_metrics = analyzer.analyze_all_teams(start_date, end_date)
    result = comparison.compare(all_metrics)
    
    return {
        "teams": result.teams,
        "metrics": result.metrics,
        "rankings": result.rankings,
        "winner": result.winner,
        "summary": result.summary,
    }


@app.get("/compare/{team1}/{team2}")
def compare_two_teams(
    team1: str,
    team2: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
):
    """Compare two teams in detail."""
    all_metrics = analyzer.analyze_all_teams(start_date, end_date)
    
    if team1 not in all_metrics or team2 not in all_metrics:
        raise HTTPException(status_code=404, detail="One or both teams not found")
    
    text_comparison = comparison.compare_two(team1, team2, all_metrics)
    
    return {
        "comparison": text_comparison,
        "team1_metrics": get_team_usage(team1, start_date, end_date),
        "team2_metrics": get_team_usage(team2, start_date, end_date),
    }


# ===== Quota Management Endpoints =====

@app.post("/quotas")
def create_quota(quota: QuotaCreate):
    """Set or update a team quota."""
    quota_manager.set_quota(
        team=quota.team,
        period=quota.period,
        max_gpu_hours=quota.max_gpu_hours,
        max_cost=quota.max_cost,
        soft_limit_pct=quota.soft_limit_pct,
        hard_limit_pct=quota.hard_limit_pct,
        rollover_unused=quota.rollover_unused,
    )
    return {"status": "ok", "message": f"Quota set for team {quota.team}"}


@app.get("/quotas/{team}")
def get_quota_status(team: str, days_remaining: int = 30):
    """Get quota status for a team."""
    # Update usage from analyzer
    metrics = analyzer.analyze_team(team)
    quota_manager.update_usage(team, metrics.total_gpu_hours, metrics.total_cost)
    
    status = quota_manager.get_status(team, days_remaining)
    
    if not status:
        raise HTTPException(status_code=404, detail="No quota set for this team")
    
    return {
        "team": status.team,
        "current_gpu_hours": status.current_gpu_hours,
        "current_cost": status.current_cost,
        "hours_remaining": status.hours_remaining,
        "cost_remaining": status.cost_remaining,
        "usage_pct": status.usage_pct,
        "alert_level": status.alert_level.value,
        "is_exceeded": status.is_exceeded,
        "days_remaining": status.days_remaining,
    }


@app.get("/quotas/{team}/alerts")
def get_quota_alerts(team: str):
    """Get active quota alerts for a team."""
    metrics = analyzer.analyze_team(team)
    quota_manager.update_usage(team, metrics.total_gpu_hours, metrics.total_cost)
    
    alerts = quota_manager.check_alerts(team)
    
    return {
        "team": team,
        "alerts": [
            {
                "level": a.level.value,
                "message": a.message,
                "usage_pct": a.usage_pct,
                "recommended_action": a.recommended_action,
                "timestamp": a.timestamp,
            }
            for a in alerts
        ],
    }


@app.post("/quotas/{team}/check-allocation")
def check_allocation(team: str, request: AllocationRequest):
    """Check if a team can allocate more resources."""
    metrics = analyzer.analyze_team(team)
    quota_manager.update_usage(team, metrics.total_gpu_hours, metrics.total_cost)
    
    can_allocate, reason = quota_manager.can_allocate(
        team,
        request.requested_hours,
        request.requested_cost,
    )
    
    return {
        "team": team,
        "can_allocate": can_allocate,
        "reason": reason,
    }


@app.get("/quotas/{team}/forecast")
def get_forecast(team: str, days_remaining: int = 30):
    """Get usage forecast for a team."""
    metrics = analyzer.analyze_team(team)
    quota_manager.update_usage(team, metrics.total_gpu_hours, metrics.total_cost)
    
    forecast = quota_manager.get_team_forecast(team, days_remaining)
    return forecast


# ===== Recommendations Endpoints =====

@app.get("/recommendations")
def get_all_recommendations(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
):
    """Get optimization recommendations for all teams."""
    all_metrics = analyzer.analyze_all_teams(start_date, end_date)
    recs = recommendation_engine.analyze(all_metrics)
    
    return {
        "recommendations": [
            {
                "team": r.team,
                "type": r.type.value,
                "priority": r.priority.value,
                "title": r.title,
                "description": r.description,
                "potential_savings": r.potential_savings,
                "potential_efficiency_gain": r.potential_efficiency_gain,
                "action_items": r.action_items,
                "estimated_effort": r.estimated_effort,
            }
            for r in recs
        ],
        "total_potential_savings": sum(r.potential_savings for r in recs),
    }


@app.get("/recommendations/{team}")
def get_team_recommendations(
    team: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
):
    """Get recommendations for a specific team."""
    all_metrics = analyzer.analyze_all_teams(start_date, end_date)
    
    if team not in all_metrics:
        raise HTTPException(status_code=404, detail="Team not found")
    
    recs = recommendation_engine.get_team_recommendations(team, all_metrics)
    summary = recommendation_engine.generate_summary(team, recs)
    
    return {
        "team": team,
        "summary": summary,
        "recommendations": [
            {
                "type": r.type.value,
                "priority": r.priority.value,
                "title": r.title,
                "description": r.description,
                "potential_savings": r.potential_savings,
                "action_items": r.action_items,
            }
            for r in recs
        ],
    }


# ===== Leaderboard Endpoints =====

@app.get("/leaderboard")
def get_leaderboard(
    category: LeaderboardCategory = LeaderboardCategory.OVERALL_EFFICIENCY,
    top_n: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
):
    """Get team leaderboard for a category."""
    all_metrics = analyzer.analyze_all_teams(start_date, end_date)
    entries = leaderboard.generate(all_metrics, category)
    
    if top_n:
        entries = entries[:top_n]
    
    return {
        "category": category.value,
        "entries": [
            {
                "rank": e.rank,
                "team": e.team,
                "score": e.score,
                "metric_value": e.metric_value,
                "badge": e.badge,
                "trend": e.trend,
                "stats": e.stats,
            }
            for e in entries
        ],
        "formatted": leaderboard.format_leaderboard(entries, category, top_n),
    }


@app.get("/leaderboard/all")
def get_all_leaderboards(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
):
    """Get leaderboards for all categories."""
    all_metrics = analyzer.analyze_all_teams(start_date, end_date)
    all_boards = leaderboard.get_all_categories(all_metrics)
    
    return {
        category.value: [
            {
                "rank": e.rank,
                "team": e.team,
                "score": e.score,
                "badge": e.badge,
            }
            for e in entries[:5]  # Top 5 for each
        ]
        for category, entries in all_boards.items()
    }


@app.get("/leaderboard/team/{team}/card")
def get_team_card(
    team: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
):
    """Get performance card for a team showing ranks across all categories."""
    all_metrics = analyzer.analyze_all_teams(start_date, end_date)
    
    if team not in all_metrics:
        raise HTTPException(status_code=404, detail="Team not found")
    
    all_boards = leaderboard.get_all_categories(all_metrics)
    card = leaderboard.format_team_card(team, all_boards)
    
    return {
        "team": team,
        "card": card,
        "ranks": {
            category.value: next(
                (e.rank for e in entries if e.team == team),
                None
            )
            for category, entries in all_boards.items()
        },
    }


@app.get("/leaderboard/team/{team}/achievements")
def get_team_achievements(team: str):
    """Get all achievements earned by a team."""
    achievements = leaderboard.get_team_achievements(team)
    
    return {
        "team": team,
        "achievements": [
            {
                "title": a.title,
                "description": a.description,
                "emoji": a.emoji,
                "earned_at": a.earned_at,
                "category": a.category.value,
            }
            for a in achievements
        ],
    }


# ===== Health Check =====

@app.get("/")
def root():
    """API root / health check."""
    return {
        "name": "Chamber Team Analytics API",
        "version": "0.1.0",
        "status": "ok",
        "endpoints": {
            "usage": "/docs#/usage",
            "comparison": "/docs#/comparison",
            "quotas": "/docs#/quotas",
            "recommendations": "/docs#/recommendations",
            "leaderboard": "/docs#/leaderboard",
        },
    }


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
