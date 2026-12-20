import asyncio
import os
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import delete, select

from app.accounts.models import Account
from app.core.settings import get_settings
from app.evidence.models import Evidence
from app.evidence.service import storage_root
from app.evidence.storage import LocalEvidenceStorage
from app.incidents.models import Incident
from app.main import app
from app.persistence.database import get_engine

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="Set TEST_DATABASE_URL to an isolated migrated PostgreSQL database to run this integration test.",
)


def test_authenticated_incident_lifecycle_and_account_isolation() -> None:
    assert TEST_DATABASE_URL == get_settings().database_url
    parsed_test_url = urlsplit(TEST_DATABASE_URL)
    assert parsed_test_url.hostname in {"localhost", "127.0.0.1", "::1"}, (
        "TEST_DATABASE_URL must point to a loopback PostgreSQL server."
    )
    assert parsed_test_url.path.strip("/").lower().endswith("_test"), (
        "TEST_DATABASE_URL must target a database whose name ends in _test."
    )
    suffix = uuid4().hex
    email_a = f"incident-a-{suffix}@example.com"
    email_b = f"incident-b-{suffix}@example.com"
    created_account_emails: list[str] = []

    async def exercise_api() -> None:
        transport_a = httpx.ASGITransport(app=app, client=("127.0.0.1", 50001))
        transport_b = httpx.ASGITransport(app=app, client=("127.0.0.1", 50002))
        async with (
            httpx.AsyncClient(transport=transport_a, base_url="http://testserver") as client_a,
            httpx.AsyncClient(transport=transport_b, base_url="http://testserver") as client_b,
        ):
            origin_headers = {"Origin": "http://localhost:5173"}
            auth_config = await client_a.get("/api/v1/auth/config")
            assert auth_config.status_code == 200
            assert auth_config.json() == {"registration_enabled": True}
            account_a = await client_a.post(
                "/api/v1/auth/register",
                headers=origin_headers,
                json={"email": email_a, "password": "long-test-password-123"},
            )
            assert account_a.status_code == 201, account_a.text
            created_account_emails.append(email_a)
            assert "httponly" in account_a.headers["set-cookie"].lower()
            assert "password" not in account_a.json()
            assert client_a.cookies.get("afterguard_session")
            csrf_a = client_a.cookies.get("afterguard_csrf")
            assert csrf_a

            ai_config = await client_a.get("/api/v1/ai/config")
            assert ai_config.status_code == 200
            assert set(ai_config.json()) == {"configured", "provider_label"}

            login_response = await client_a.post(
                "/api/v1/auth/login",
                headers=origin_headers,
                json={"email": email_a, "password": "long-test-password-123"},
            )
            assert login_response.status_code == 200, login_response.text
            csrf_a = client_a.cookies.get("afterguard_csrf")
            assert csrf_a

            create_response = await client_a.post(
                "/api/v1/incidents",
                headers={**origin_headers, "X-CSRF-Token": csrf_a},
                json={
                    "incident_type": "account_compromise",
                    "summary": "Unexpected sign-in notice",
                    "occurred_at": "2026-12-07T10:15:00+05:30",
                    "details": {
                        "account_category": "email",
                        "signs": ["unexpected_sign_in_alert"],
                        "still_has_access": True,
                    },
                },
            )
            assert create_response.status_code == 201, create_response.text
            incident_id = create_response.json()["id"]

            assistance_without_consent = await client_a.post(
                f"/api/v1/incidents/{incident_id}/assistance",
                headers={**origin_headers, "X-CSRF-Token": csrf_a},
                json={"consent_to_external_processing": False},
            )
            assert assistance_without_consent.status_code == 400
            assert assistance_without_consent.json()["error"]["code"] == "external_processing_consent_required"

            plan_response = await client_a.get(f"/api/v1/incidents/{incident_id}/recovery-actions")
            assert plan_response.status_code == 200, plan_response.text
            plan = plan_response.json()
            assert [action["priority"] for action in plan["actions"]] == [1, 2, 3]
            action_key = plan["actions"][0]["key"]
            assert plan["actions"][0]["status"] == "not_started"
            assert plan["actions"][0]["sources"][0]["url"].startswith("https://")

            evidence_response = await client_a.post(
                f"/api/v1/incidents/{incident_id}/evidence",
                headers={
                    **origin_headers,
                    "X-CSRF-Token": csrf_a,
                    "Content-Type": "application/octet-stream",
                    "X-Evidence-Filename": "sample.pdf",
                    "X-Evidence-Category": "transaction_record",
                    "X-Evidence-Label": "Alert%20copy",
                },
                content=b"%PDF-1.7\nAfterGuard integration fixture only.",
            )
            assert evidence_response.status_code == 201, evidence_response.text
            evidence = evidence_response.json()
            assert evidence["original_filename"] == "sample.pdf"
            assert evidence["label"] == "Alert copy"
            assert evidence["sha256"]

            evidence_list = await client_a.get(f"/api/v1/incidents/{incident_id}/evidence")
            assert evidence_list.status_code == 200
            assert [item["id"] for item in evidence_list.json()] == [evidence["id"]]

            evidence_download = await client_a.get(
                f"/api/v1/incidents/{incident_id}/evidence/{evidence['id']}/download"
            )
            assert evidence_download.status_code == 200
            assert evidence_download.content.startswith(b"%PDF-")
            assert evidence_download.headers["content-type"] == "application/octet-stream"
            assert "attachment" in evidence_download.headers["content-disposition"]
            assert evidence_download.headers["x-content-type-options"] == "nosniff"

            progress_response = await client_a.patch(
                f"/api/v1/incidents/{incident_id}/recovery-actions/{action_key}",
                headers={**origin_headers, "X-CSRF-Token": csrf_a},
                json={"status": "completed"},
            )
            assert progress_response.status_code == 200, progress_response.text
            completed_action = next(
                item for item in progress_response.json()["actions"] if item["key"] == action_key
            )
            assert completed_action["status"] == "completed"
            assert completed_action["completed_at"]

            invalid_progress = await client_a.patch(
                f"/api/v1/incidents/{incident_id}/recovery-actions/not-an-action",
                headers={**origin_headers, "X-CSRF-Token": csrf_a},
                json={"status": "completed"},
            )
            assert invalid_progress.status_code == 404

            missing_csrf = await client_a.post(
                "/api/v1/incidents",
                headers=origin_headers,
                json={
                    "incident_type": "account_compromise",
                    "summary": "This must be rejected",
                    "details": {"account_category": "email", "signs": ["unrecognized_activity"]},
                },
            )
            assert missing_csrf.status_code == 403

            list_response = await client_a.get("/api/v1/incidents")
            assert list_response.status_code == 200
            assert [item["id"] for item in list_response.json()] == [incident_id]

            update_response = await client_a.put(
                f"/api/v1/incidents/{incident_id}",
                headers={**origin_headers, "X-CSRF-Token": csrf_a},
                json={
                    "incident_type": "account_compromise",
                    "summary": "Recovery email was changed",
                    "details": {
                        "account_category": "email",
                        "signs": ["recovery_info_changed"],
                        "still_has_access": False,
                    },
                },
            )
            assert update_response.status_code == 200, update_response.text
            assert update_response.json()["summary"] == "Recovery email was changed"

            account_b = await client_b.post(
                "/api/v1/auth/register",
                headers=origin_headers,
                json={"email": email_b, "password": "another-test-password-456"},
            )
            assert account_b.status_code == 201, account_b.text
            created_account_emails.append(email_b)
            list_b = await client_b.get("/api/v1/incidents")
            assert list_b.status_code == 200
            assert list_b.json() == []
            hidden_incident = await client_b.get(f"/api/v1/incidents/{incident_id}")
            assert hidden_incident.status_code == 404
            hidden_plan = await client_b.get(f"/api/v1/incidents/{incident_id}/recovery-actions")
            assert hidden_plan.status_code == 404
            hidden_evidence = await client_b.get(
                f"/api/v1/incidents/{incident_id}/evidence/{evidence['id']}/download"
            )
            assert hidden_evidence.status_code == 404

            logout_response = await client_a.post(
                "/api/v1/auth/logout",
                headers={**origin_headers, "X-CSRF-Token": csrf_a},
            )
            assert logout_response.status_code == 204
            me_after_logout = await client_a.get("/api/v1/auth/me")
            assert me_after_logout.status_code == 401

    try:
        asyncio.run(exercise_api())
    finally:
        engine = get_engine()
        if engine is not None and created_account_emails:
            with engine.begin() as connection:
                keys = connection.execute(
                    select(Evidence.storage_key)
                    .join(Incident, Evidence.incident_id == Incident.id)
                    .join(Account, Incident.account_id == Account.id)
                    .where(Account.email.in_(created_account_emails))
                ).scalars().all()
                storage = LocalEvidenceStorage(storage_root(get_settings().evidence_storage_path))
                for key in keys:
                    storage.delete(key)
                connection.execute(delete(Account).where(Account.email.in_(created_account_emails)))
