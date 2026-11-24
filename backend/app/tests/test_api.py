import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.core.database import get_db, Base
from app.db.seed import seed_database


@pytest.fixture(scope="module")
def client(test_engine):
    # Ensure fresh schema
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    # Seed admin and initial roles into test database
    seed_db = TestingSessionLocal()
    seed_database(seed_db)
    seed_db.close()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def test_health_check(client: TestClient):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "Retail Intelligence Platform" in data["service"]


def test_auth_login_and_me(client: TestClient):
    """Test user login and fetching current user profile."""
    login_res = client.post(
        "/api/v1/auth/login/json",
        json={"username": "admin", "password": "Admin123456!"}
    )
    assert login_res.status_code == 200
    token_data = login_res.json()
    assert "access_token" in token_data
    token = token_data["access_token"]

    # Call /auth/me with Bearer token
    headers = {"Authorization": f"Bearer {token}"}
    me_res = client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    user_info = me_res.json()
    assert user_info["username"] == "admin"
    assert user_info["email"] == "admin@retailstore.vn"


def test_products_api(client: TestClient):
    """Test creating and retrieving products via API."""
    # Login first
    login_res = client.post(
        "/api/v1/auth/login/json",
        json={"username": "admin", "password": "Admin123456!"}
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create Product
    product_payload = {
        "sku": "API-TEST-PROD-01",
        "barcode": "999888777666",
        "name": "API Test Green Tea",
        "unit_of_measure": "can",
        "cost_price": "10000.00",
        "selling_price": "18000.00",
        "tax_rate": "0.1000"
    }
    create_res = client.post("/api/v1/products", json=product_payload, headers=headers)
    assert create_res.status_code == 201
    created_data = create_res.json()
    assert created_data["sku"] == "API-TEST-PROD-01"
    assert created_data["name"] == "API Test Green Tea"

    # List Products
    list_res = client.get("/api/v1/products", headers=headers)
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] >= 1
    assert any(p["sku"] == "API-TEST-PROD-01" for p in list_data["items"])
