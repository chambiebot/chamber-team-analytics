# Chamber Team Analytics

**Team-level GPU analytics for Chamber** — Track usage, compare teams, manage quotas, and optimize GPU efficiency with gamification.

## Features

### 📊 **Usage Analytics**
- Track GPU hours, costs, and efficiency per team
- Detailed breakdowns by user, GPU type, and date
- Memory and compute utilization metrics
- Waste detection (sessions with <20% utilization)

### 🤝 **Team Comparison**
- Side-by-side team comparisons
- Automated rankings across multiple metrics
- Identify efficiency gaps and leaders
- Detailed cost and performance analysis

### 📈 **Quota Management**
- Set GPU hour and cost quotas per team
- Soft and hard limit alerts
- Usage forecasting
- Pre-allocation checks
- Overage notifications

### 💡 **Smart Recommendations**
- Automated optimization suggestions
- Cost reduction opportunities
- Efficiency improvement actions
- Training recommendations
- Priority-ranked action items

### 🏆 **Gamified Leaderboards**
- Multiple ranking categories
- Achievement system
- Team performance cards
- Trend tracking
- Friendly competition to drive efficiency

## Installation

```bash
cd chamber-team-analytics
pip install -e .
```

## Quick Start

### Python API

```python
from chamber_teams import UsageAnalyzer, TeamComparison, QuotaManager, Leaderboard

# Track usage
analyzer = UsageAnalyzer()
analyzer.add_usage(
    team="ml-team",
    user="alice",
    gpu_type="A100",
    hours=10.0,
    utilization_pct=85.0
)

# Analyze team
metrics = analyzer.analyze_team("ml-team")
print(f"Team efficiency: {metrics.efficiency_score}/100")
print(f"Total cost: ${metrics.total_cost:.2f}")
print(f"Waste: {metrics.waste_hours}h (${metrics.waste_cost:.2f})")

# Compare teams
all_metrics = analyzer.analyze_all_teams()
comparison = TeamComparison()
result = comparison.compare(all_metrics)
print(f"Winner: {result.winner}")

# Set quotas
quota_manager = QuotaManager()
quota_manager.set_quota(
    team="ml-team",
    period=QuotaPeriod.MONTHLY,
    max_gpu_hours=1000.0,
    max_cost=2500.0
)

# Generate leaderboard
board = Leaderboard()
entries = board.generate(all_metrics, LeaderboardCategory.OVERALL_EFFICIENCY)
print(board.format_leaderboard(entries))
```

### REST API

Start the FastAPI server:

```bash
python -m chamber_teams.api
# or
uvicorn chamber_teams.api:app --reload
```

API will be available at `http://localhost:8000`

Interactive docs: `http://localhost:8000/docs`

#### Example API Calls

```bash
# Add usage
curl -X POST http://localhost:8000/usage/add \
  -H "Content-Type: application/json" \
  -d '{
    "team": "ml-team",
    "user": "alice",
    "gpu_type": "A100",
    "hours": 10.0,
    "utilization_pct": 85.0
  }'

# Get team metrics
curl http://localhost:8000/usage/team/ml-team

# Compare teams
curl http://localhost:8000/compare

# Get leaderboard
curl http://localhost:8000/leaderboard?category=overall_efficiency

# Get recommendations
curl http://localhost:8000/recommendations/ml-team

# Set quota
curl -X POST http://localhost:8000/quotas \
  -H "Content-Type: application/json" \
  -d '{
    "team": "ml-team",
    "period": "monthly",
    "max_gpu_hours": 1000.0,
    "max_cost": 2500.0
  }'

# Check quota status
curl http://localhost:8000/quotas/ml-team
```

## Modules

### `usage_analyzer.py`
Core analytics engine that processes GPU usage data and calculates:
- GPU hours and costs per team
- Utilization percentages
- Memory efficiency
- Waste detection
- Efficiency scores (composite metric)

### `comparison.py`
Compare teams across multiple dimensions:
- Side-by-side metrics
- Automated rankings
- Winner determination
- Detailed two-team comparisons

### `quotas.py`
Quota management system with:
- Flexible quota periods (daily, weekly, monthly, quarterly)
- Soft and hard limits
- Alert levels (info, warning, critical)
- Usage forecasting
- Pre-allocation checks

### `recommendations.py`
AI-powered recommendation engine that generates:
- Cost reduction opportunities
- Efficiency improvements
- Resource reallocation suggestions
- Training needs identification
- Prioritized action items with potential savings

### `leaderboard.py`
Gamification system featuring:
- Multiple leaderboard categories
- Achievement/badge system
- Performance cards
- Trend tracking
- Friendly competition

### `api.py`
FastAPI REST interface providing:
- Full CRUD operations
- Real-time analytics
- WebSocket support (planned)
- Interactive documentation
- Type-safe endpoints

## Leaderboard Categories

1. **Overall Efficiency** - Composite score of utilization and memory efficiency
2. **GPU Utilization** - How well teams use allocated GPU compute
3. **Cost Efficiency** - Cost per GPU hour
4. **Waste Reduction** - Minimizing idle/underutilized sessions
5. **Memory Efficiency** - GPU memory utilization

## Achievements

Teams can earn achievements like:
- 🏆 **Efficiency Master** - 90%+ efficiency score
- ♻️ **Zero Waste Champion** - <5% waste
- 💰 **Cost Optimizer** - <$2/GPU hour
- ⚡ **GPU Maximizer** - 85%+ utilization
- 👑 **Consistency King** - Top 3 for 3+ periods

## Recommendation Types

- **Cost Reduction** - Identify waste and overspending
- **Efficiency Improvement** - Boost utilization
- **Resource Reallocation** - Optimize distribution
- **Training Needed** - Skills gaps identified
- **Quota Adjustment** - Right-size allocations

## Architecture

```
chamber-team-analytics/
├── src/chamber_teams/
│   ├── __init__.py
│   ├── usage_analyzer.py      # Core analytics
│   ├── comparison.py           # Team comparisons
│   ├── quotas.py              # Quota management
│   ├── recommendations.py     # Optimization engine
│   ├── leaderboard.py         # Gamification
│   └── api.py                 # FastAPI server
├── tests/
│   ├── test_usage_analyzer.py
│   ├── test_comparison.py
│   ├── test_quotas.py
│   ├── test_leaderboard.py
│   └── test_api.py
├── README.md
└── pyproject.toml
```

## Testing

```bash
pytest tests/ -v
```

## Integration with Chamber

This package is designed to integrate with Chamber's GPU infrastructure:

1. **Data Collection**: Hook into Chamber's job scheduler to automatically record GPU usage
2. **Quota Enforcement**: Integrate with Chamber's allocation system to enforce quotas
3. **Dashboards**: Embed leaderboards and metrics in Chamber's web UI
4. **Alerts**: Connect to notification systems for quota warnings

## Configuration

Customize GPU cost rates:

```python
analyzer = UsageAnalyzer(cost_rates={
    "A100": 2.50,
    "H100": 4.00,
    "V100": 1.50,
    "A6000": 1.20,
})
```

Adjust recommendation thresholds:

```python
RecommendationEngine.THRESHOLDS = {
    "low_utilization": 60.0,  # Lower threshold
    "high_waste": 10.0,       # Stricter waste limit
}
```

## Contributing

This is a Chamber internal tool. Contributions welcome!

## License

MIT License - see LICENSE file

---

**Built with ❤️ for efficient GPU usage**
