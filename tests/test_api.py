"""Tests for FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient
from chamber_teams.api import app

client = TestClient(app)


def test_root():
    """Test API root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_health():
    """Test health check."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_add_and_get_usage():
    """Test adding and retrieving usage."""
    # Add usage
    usage_data = {
        "team": "test-team",
        "user": "test-user",
        "gpu_type": "A100",
        "hours": 10.0,
        "utilization_pct": 85.0,
    }
    
    response = client.post("/usage/add", json=usage_data)
    assert response.status_code == 200
    
    # Get usage
    response = client.get("/usage/team/test-team")
    assert response.status_code == 200
    data = response.json()
    assert data["team"] == "test-team"
    assert data["total_gpu_hours"] == 10.0


def test_compare_endpoint():
    """Test team comparison endpoint."""
    # Add data for two teams
    client.post("/usage/add", json={
        "team": "team-a", "user": "u1", "gpu_type": "A100",
        "hours": 10.0, "utilization_pct": 90.0
    })
    client.post("/usage/add", json={
        "team": "team-b", "user": "u2", "gpu_type": "A100",
        "hours": 10.0, "utilization_pct": 70.0
    })
    
    response = client.get("/compare")
    assert response.status_code == 200
    data = response.json()
    assert len(data["teams"]) == 2
    assert data["winner"] in ["team-a", "team-b"]


def test_quota_endpoints():
    """Test quota management endpoints."""
    # Set quota
    quota_data = {
        "team": "quota-team",
        "period": "monthly",
        "max_gpu_hours": 100.0,
        "max_cost": 250.0,
    }
    
    response = client.post("/quotas", json=quota_data)
    assert response.status_code == 200
    
    # Add usage
    client.post("/usage/add", json={
        "team": "quota-team", "user": "u1", "gpu_type": "A100",
        "hours": 75.0, "utilization_pct": 80.0
    })
    
    # Get quota status
    response = client.get("/quotas/quota-team")
    assert response.status_code == 200
    data = response.json()
    assert data["team"] == "quota-team"
    assert data["usage_pct"] == 75.0


def test_leaderboard_endpoint():
    """Test leaderboard endpoints."""
    # Add data for multiple teams
    for i, team in enumerate(["alpha", "beta", "gamma"]):
        client.post("/usage/add", json={
            "team": team, "user": f"u{i}", "gpu_type": "A100",
            "hours": 10.0, "utilization_pct": 90.0 - i * 10
        })
    
    response = client.get("/leaderboard")
    assert response.status_code == 200
    data = response.json()
    assert len(data["entries"]) == 3
    assert data["entries"][0]["rank"] == 1


def test_recommendations_endpoint():
    """Test recommendations endpoint."""
    # Add team with low utilization
    client.post("/usage/add", json={
        "team": "wasteful-team", "user": "u1", "gpu_type": "A100",
        "hours": 20.0, "utilization_pct": 30.0  # Low!
    })
    
    response = client.get("/recommendations/wasteful-team")
    assert response.status_code == 200
    data = response.json()
    assert data["team"] == "wasteful-team"
    assert len(data["recommendations"]) > 0
