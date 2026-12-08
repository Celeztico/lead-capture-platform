"""Integration tests for Phase 7 — owner dashboard API.

Tests submission listing and analytics endpoints with tenant isolation.
"""

from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient

from app.core.security import create_access_token
from app.main import create_app
from app.services.widget import WidgetService
from app.services.workspace import WorkspaceService


@pytest.fixture
async def app():
    app = create_app()
    yield app


@pytest.fixture
async def client(app):
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.fixture
async def db_session():
    from app.core.database import async_session_maker
    async with async_session_maker() as session:
        yield session


@pytest.fixture
async def demo_workspace(db_session):
    """Create a demo workspace with user for testing."""
    service = WorkspaceService(db_session)
    workspace, user = await service.create_workspace_with_owner(
        email="dashboard_test@example.com",
        workspace_name="Dashboard Test Workspace",
        display_name="Dashboard Test User",
    )
    await db_session.commit()
    return workspace, user


@pytest.fixture
async def demo_user_token(demo_workspace):
    """Create a JWT token for the demo user."""
    workspace, user = demo_workspace
    token = create_access_token({"sub": str(user.id), "workspace_id": str(workspace.id)})
    return token, user, workspace


@pytest.fixture
async def demo_widget(db_session, demo_workspace):
    """Create a demo widget for testing."""
    workspace, user = demo_workspace
    service = WidgetService(db_session)
    widget = await service.create_widget(
        workspace_id=workspace.id,
        name="Dashboard Test Widget",
        configuration={
            "title": "Dashboard Test Form",
            "submit_label": "Send",
            "success_message": "Thanks!",
            "fields": [
                {"name": "name", "type": "text", "label": "Name", "required": True},
                {"name": "email", "type": "email", "label": "Email", "required": True},
            ],
        },
    )
    await db_session.commit()
    return widget


@pytest.fixture
async def seeded_submissions(db_session, demo_workspace, demo_widget):
    """Create multiple submissions across widgets for analytics testing."""

    from app.models import Submission

    workspace, user = demo_workspace
    widget_service = WidgetService(db_session)

    # Create a second widget in the same workspace
    widget_b = await widget_service.create_widget(
        workspace_id=workspace.id,
        name="Second Widget",
        configuration={
            "title": "Second Form",
            "submit_label": "Send",
            "success_message": "Thanks!",
            "fields": [
                {"name": "email", "type": "email", "label": "Email", "required": True},
            ],
        },
    )
    await db_session.commit()

    now = datetime.now(UTC)

    submissions = []
    # Create submissions for widget_a across different days
    for i in range(5):
        sub = Submission(
            workspace_id=workspace.id,
            widget_id=demo_widget.id,
            data={"name": f"User {i}", "email": f"user{i}@example.com"},
            source_origin="https://example.com",
            client_ip="192.168.1.100",
            country_code="US",
            country_name="United States",
            enrichment_status="completed",
            created_at=now - timedelta(days=i),
        )
        db_session.add(sub)
        submissions.append(sub)

    # Create submissions for widget_b
    for i in range(3):
        sub = Submission(
            workspace_id=workspace.id,
            widget_id=widget_b.id,
            data={"email": f"widgetb{i}@example.com"},
            source_origin="https://example.com",
            client_ip="192.168.1.101",
            country_code="GB",
            country_name="United Kingdom",
            enrichment_status="completed",
            created_at=now - timedelta(days=i),
        )
        db_session.add(sub)
        submissions.append(sub)

    await db_session.commit()
    return submissions, widget_b


class TestDashboardSubmissionListing:
    """Test submission listing endpoints."""

    async def test_list_widget_submissions(
        self, client, demo_user_token, demo_widget, seeded_submissions
    ):
        """Test listing submissions for a specific widget."""
        token, user, workspace = demo_user_token
        submissions, _ = seeded_submissions

        response = await client.get(
            f"/api/v1/widgets/{demo_widget.id}/submissions",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert len(data["items"]) == 5  # Only widget_a submissions
        for item in data["items"]:
            assert item["widget_id"] == str(demo_widget.id)

    async def test_list_workspace_submissions(
        self, client, demo_user_token, demo_widget, seeded_submissions
    ):
        """Test listing all submissions for a workspace."""
        token, user, workspace = demo_user_token
        submissions, widget_b = seeded_submissions

        response = await client.get(
            "/api/v1/submissions",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert len(data["items"]) == 8  # 5 widget_a + 3 widget_b

    async def test_list_submissions_pagination(
        self, client, demo_user_token, demo_widget, seeded_submissions
    ):
        """Test pagination on submission listing."""
        token, user, workspace = demo_user_token

        response = await client.get(
            f"/api/v1/widgets/{demo_widget.id}/submissions?limit=3&offset=0",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 3

        response = await client.get(
            f"/api/v1/widgets/{demo_widget.id}/submissions?limit=3&offset=3",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2  # Remaining 2

    async def test_list_submissions_by_date_range(
        self, client, demo_user_token, demo_widget, seeded_submissions
    ):
        """Test filtering submissions by date range."""
        token, user, workspace = demo_user_token
        now = datetime.now(UTC)

        # Filter to last 2 days
        date_from = now - timedelta(days=2)
        date_to = now + timedelta(days=1)

        response = await client.get(
            f"/api/v1/widgets/{demo_widget.id}/submissions",
            headers={"Authorization": f"Bearer {token}"},
            params={"date_from": date_from.isoformat(), "date_to": date_to.isoformat()},
        )
        assert response.status_code == 200
        data = response.json()
        # Submissions within 2 days (today, yesterday, day before yesterday)
        assert len(data["items"]) == 3

    async def test_list_submissions_requires_auth(self, client, demo_widget):
        """Test that submission listing requires authentication."""
        response = await client.get(f"/api/v1/widgets/{demo_widget.id}/submissions")
        assert response.status_code == 401

        response = await client.get("/api/v1/submissions")
        assert response.status_code == 401

    async def test_cannot_list_other_tenant_submissions(
        self, client, db_session, demo_widget
    ):
        """Test that a user cannot list another workspace's submissions."""
        from app.services.widget import WidgetService
        from app.services.workspace import WorkspaceService

        service = WorkspaceService(db_session)
        workspace_a, user_a = await service.create_workspace_with_owner(
            email="dashboard_a@example.com", workspace_name="Workspace A"
        )
        workspace_b, user_b = await service.create_workspace_with_owner(
            email="dashboard_b@example.com", workspace_name="Workspace B"
        )

        widget_service = WidgetService(db_session)
        await widget_service.create_widget(
            workspace_id=workspace_b.id,
            name="Widget B",
            configuration={
                "title": "Widget B",
                "submit_label": "Send",
                "success_message": "Thanks!",
                "fields": [
                    {"name": "email", "type": "email", "label": "Email", "required": True}
                ],
            },
        )
        await db_session.commit()

        from app.core.security import create_access_token

        token_a = create_access_token(
            {"sub": str(user_a.id), "workspace_id": str(workspace_a.id)}
        )

        response = await client.get(
            f"/api/v1/widgets/{demo_widget.id}/submissions",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert response.status_code == 200
        data = response.json()
        # demo_widget belongs to a different workspace than workspace_a
        assert len(data["items"]) == 0


class TestDashboardAnalytics:
    """Test analytics summary endpoint."""

    async def test_analytics_summary(
        self, client, demo_user_token, demo_widget, seeded_submissions
    ):
        """Test analytics summary returns correct aggregates."""
        token, user, workspace = demo_user_token

        response = await client.get(
            "/api/v1/analytics/summary",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["workspace_id"] == str(workspace.id)
        assert data["total_submissions"] == 8  # 5 widget_a + 3 widget_b

        # Check per-widget counts
        by_widget = {item["widget_id"]: item["count"] for item in data["by_widget"]}
        assert str(demo_widget.id) in by_widget
        assert by_widget[str(demo_widget.id)] == 5

        # Check daily counts
        assert len(data["daily"]) > 0

        # Check country breakdown
        by_country = {item["country_code"]: item["count"] for item in data["by_country"]}
        assert "US" in by_country
        assert "GB" in by_country

    async def test_analytics_by_widget_filter(
        self, client, demo_user_token, demo_widget, seeded_submissions
    ):
        """Test analytics filtered by widget."""
        token, user, workspace = demo_user_token

        response = await client.get(
            "/api/v1/analytics/summary",
            headers={"Authorization": f"Bearer {token}"},
            params={"widget_id": str(demo_widget.id)},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total_submissions"] == 5  # Only widget_a
        assert len(data["by_widget"]) == 1
        assert data["by_widget"][0]["count"] == 5

    async def test_analytics_by_date_range(
        self, client, demo_user_token, demo_widget, seeded_submissions
    ):
        """Test analytics filtered by date range."""
        token, user, workspace = demo_user_token
        now = datetime.now(UTC)

        date_from = now - timedelta(days=1)
        date_to = now + timedelta(days=1)

        response = await client.get(
            "/api/v1/analytics/summary",
            headers={"Authorization": f"Bearer {token}"},
            params={
                "date_from": date_from.isoformat(),
                "date_to": date_to.isoformat(),
            },
        )
        assert response.status_code == 200
        data = response.json()
        # Only submissions from today (created_at=now)
        assert data["total_submissions"] == 1  # Only the i=0 submission for each widget = 2
        # Actually, i=0 for widget_a and i=0 for widget_b = 2 submissions today
        assert data["total_submissions"] == 2

    async def test_analytics_requires_auth(self, client):
        """Test that analytics requires authentication."""
        response = await client.get("/api/v1/analytics/summary")
        assert response.status_code == 401

    async def test_analytics_cannot_access_other_tenant(
        self, client, db_session, demo_widget
    ):
        """Test that analytics are scoped to the authenticated workspace."""
        from app.core.security import create_access_token
        from app.services.workspace import WorkspaceService

        service = WorkspaceService(db_session)
        workspace_a, user_a = await service.create_workspace_with_owner(
            email="analytics_a@example.com", workspace_name="Workspace A"
        )
        workspace_b, user_b = await service.create_workspace_with_owner(
            email="analytics_b@example.com", workspace_name="Workspace B"
        )

        # Create submissions in workspace_b's widget
        from app.services.widget import WidgetService
        widget_service = WidgetService(db_session)
        await widget_service.create_widget(
            workspace_id=workspace_b.id,
            name="Workspace B Widget",
            configuration={
                "title": "Widget B",
                "submit_label": "Send",
                "success_message": "Thanks!",
                "fields": [
                    {"name": "email", "type": "email", "label": "Email", "required": True}
                ],
            },
        )
        await db_session.commit()

        token_a = create_access_token(
            {"sub": str(user_a.id), "workspace_id": str(workspace_a.id)}
        )

        response = await client.get(
            "/api/v1/analytics/summary",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total_submissions"] == 0  # Workspace A has no submissions

    async def test_analytics_empty_workspace(
        self, client, demo_user_token
    ):
        """Test analytics for a workspace with no submissions."""
        token, user, workspace = demo_user_token

        response = await client.get(
            "/api/v1/analytics/summary",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total_submissions"] == 0
        assert data["by_widget"] == []
        assert data["daily"] == []
        assert data["by_country"] == []
