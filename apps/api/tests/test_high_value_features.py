from fastapi.testclient import TestClient

from app.core.vault import decrypt_secret, encrypt_secret


def _register(client: TestClient, name: str, email: str, city: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "tenant_name": name,
            "full_name": f"{name} Owner",
            "email": email,
            "password": "StrongPassword123!",
            "industry": "plumbing",
            "city": city,
            "province": "ON",
        },
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_vault_encrypt_decrypt_roundtrip() -> None:
    token = "oauth-refresh-token-secret-xyz"
    encrypted = encrypt_secret(token)
    assert encrypted != token
    assert decrypt_secret(encrypted) == token


def test_public_demo_request_and_website_enquiry_capture(client: TestClient) -> None:
    demo = client.post(
        "/api/v1/public/demo-requests",
        json={"company_name": "Ontario Drain Pros", "work_email": "info@drainpros.ca"},
    )
    assert demo.status_code == 201
    assert demo.json()["company_name"] == "Ontario Drain Pros"

    headers = _register(client, "Capture Plumbing", "owner@capture.ca", "Toronto")
    loc = client.get("/api/v1/locations", headers=headers).json()[0]

    # Public website enquiry capture
    cap1 = client.post(
        f"/api/v1/public/enquiries/{loc['id']}",
        json={
            "contact_name": "Nadia Roy",
            "phone": "416-555-0888",
            "service_requested": "leak_repair",
            "source_channel": "organic_seo",
        },
    )
    assert cap1.status_code == 201
    assert cap1.json()["status"] == "created"

    # Duplicate public submission merges cleanly
    cap2 = client.post(
        f"/api/v1/public/enquiries/{loc['id']}",
        json={"contact_name": "Nadia R.", "phone": "+1 416 555 0888"},
    )
    assert cap2.status_code == 201
    assert cap2.json()["is_duplicate_merged"] is True
    assert cap2.json()["lead_id"] == cap1.json()["lead_id"]

    # CSV export includes Nadia Roy
    csv_resp = client.get("/api/v1/leads/export.csv", headers=headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "Nadia Roy" in csv_resp.text


def test_password_change_dsar_export_and_workspace_deletion(client: TestClient) -> None:
    headers = _register(client, "DSAR HVAC", "owner@dsarhvac.ca", "Montreal")

    # Wrong current password rejected
    bad_pw = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "WrongPassword!", "new_password": "NewStrongPassword123!"},
    )
    assert bad_pw.status_code == 400

    # Valid password change succeeds
    good_pw = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={
            "current_password": "StrongPassword123!",
            "new_password": "NewStrongPassword123!",
        },
    )
    assert good_pw.status_code == 200

    # DSAR export returns tenant JSON
    export_resp = client.get("/api/v1/tenants/current/export", headers=headers)
    assert export_resp.status_code == 200
    assert export_resp.json()["tenant"]["name"] == "DSAR HVAC"

    # Customers CSV export works
    cust_csv = client.get("/api/v1/customers/export.csv", headers=headers)
    assert cust_csv.status_code == 200

    # DSAR delete workspace permanently removes tenant
    del_resp = client.delete("/api/v1/tenants/current", headers=headers)
    assert del_resp.status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
