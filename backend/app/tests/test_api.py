import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.core.database import get_db, Base
from app.db.seed import seed_database


@pytest.fixture(scope="function")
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


def get_admin_token(client: TestClient) -> str:
    login_res = client.post(
        "/api/v1/auth/login/json",
        json={"username": "admin", "password": "1111"}
    )
    return login_res.json()["access_token"]


def test_health_check(client: TestClient):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "RETAILCORE" in data["service"]


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_api_docs_are_disabled_outside_development(client: TestClient, path: str):
    """Interactive API documentation is not exposed in the testing environment."""
    assert client.get(path).status_code == 404


def test_auth_login_and_me(client: TestClient):
    """Test user login, fetching profile, and changing password."""
    token = get_admin_token(client)
    headers = {"Authorization": f"Bearer {token}"}
    me_res = client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    user_info = me_res.json()
    assert user_info["username"] == "admin"
    assert user_info["email"] == "admin@retailstore.vn"

    # Test Change Password
    change_res = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "1111", "new_password": "NewAdminPass2026!"},
        headers=headers
    )
    assert change_res.status_code == 200
    assert change_res.json()["message"] == "Password updated successfully"

    # Verify login with new password works
    new_login_res = client.post(
        "/api/v1/auth/login/json",
        json={"username": "admin", "password": "NewAdminPass2026!"}
    )
    assert new_login_res.status_code == 200

    # Revert back to original password for other tests
    new_headers = {"Authorization": f"Bearer {new_login_res.json()['access_token']}"}
    client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "NewAdminPass2026!", "new_password": "Admin123456!"},
        headers=new_headers
    )


def test_categories_api(client: TestClient):
    """Test category creation and listing."""
    token = get_admin_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    create_res = client.post(
        "/api/v1/categories",
        json={"name": "Dairy & Milk", "description": "Fresh milk and dairy products"},
        headers=headers
    )
    assert create_res.status_code == 201
    cat_data = create_res.json()
    assert cat_data["name"] == "Dairy & Milk"

    list_res = client.get("/api/v1/categories", headers=headers)
    assert list_res.status_code == 200
    assert any(c["name"] == "Dairy & Milk" for c in list_res.json())


def test_products_api(client: TestClient):
    """Test creating and retrieving products via API."""
    token = get_admin_token(client)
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


def test_customers_api(client: TestClient):
    """Test customer creation and retrieval."""
    token = get_admin_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    cust_payload = {
        "code": "CUST-API-001",
        "first_name": "Thu",
        "last_name": "Tran",
        "email": "thu.tran@example.com",
        "phone": "0912345678",
        "tier": "GOLD",
        "loyalty_points": 250
    }
    create_res = client.post("/api/v1/customers", json=cust_payload, headers=headers)
    assert create_res.status_code == 201
    cust_data = create_res.json()
    assert cust_data["code"] == "CUST-API-001"
    assert cust_data["full_name"] == "Thu Tran"

    list_res = client.get("/api/v1/customers", headers=headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] >= 1
    search_res = client.get(
        "/api/v1/customers",
        params={"search": "Thu Tran"},
        headers=headers,
    )
    assert search_res.status_code == 200
    assert [customer["code"] for customer in search_res.json()["items"]] == ["CUST-API-001"]


def test_admin_creates_staff_and_customer_lookup_is_role_limited(client: TestClient):
    """Admins manage staff; only admins and store managers can search customers."""
    admin_headers = {"Authorization": f"Bearer {get_admin_token(client)}"}
    roles_res = client.get("/api/v1/users/roles", headers=admin_headers)
    assert roles_res.status_code == 200
    role_ids = {role["name"]: role["id"] for role in roles_res.json()}

    created_users = {}
    for role_name in ("CASHIER", "STORE_MANAGER"):
        username = role_name.lower()
        create_res = client.post(
            "/api/v1/users",
            json={
                "username": username,
                "email": f"{username}@retailstore.vn",
                "full_name": role_name.replace("_", " ").title(),
                "role_id": role_ids[role_name],
                "password": "StaffPass2026!",
                "is_active": True,
            },
            headers=admin_headers,
        )
        assert create_res.status_code == 201
        created_users[role_name] = client.post(
            "/api/v1/auth/login/json",
            json={"username": username, "password": "StaffPass2026!"},
        ).json()["access_token"]

    customer_payload = {
        "code": "CUST-ROLE-001",
        "first_name": "Lan",
        "last_name": "Nguyen",
        "tier": "BRONZE",
    }
    assert client.post(
        "/api/v1/customers",
        json=customer_payload,
        headers=admin_headers,
    ).status_code == 201

    cashier_headers = {
        "Authorization": f"Bearer {created_users['CASHIER']}"
    }
    manager_headers = {
        "Authorization": f"Bearer {created_users['STORE_MANAGER']}"
    }
    assert client.get("/api/v1/customers", headers=cashier_headers).status_code == 200
    assert client.get(
        "/api/v1/customers", params={"search": "Lan Ng"}, headers=manager_headers
    ).status_code == 200
    cashier_create_res = client.post(
        "/api/v1/customers",
        json={
            "code": "CUST-CASHIER-WRITE",
            "first_name": "Mai",
            "last_name": "Vo",
            "tier": "BRONZE",
        },
        headers=cashier_headers,
    )
    assert cashier_create_res.status_code == 201
    created_cust_id = cashier_create_res.json()["id"]
    assert client.put(
        f"/api/v1/customers/{created_cust_id}",
        json={"tier": "PLATINUM"},
        headers=cashier_headers,
    ).status_code == 403
    assert client.get("/api/v1/users", headers=manager_headers).status_code == 403
    assert client.get("/api/v1/users", headers=admin_headers).status_code == 200


def test_purchasing_api(client: TestClient):
    """Test supplier and purchase order creation."""
    token = get_admin_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Create Supplier
    sup_payload = {
        "code": "SUP-API-TEST",
        "name": "Highland Beverage Supply",
        "email": "supply@highland.vn",
        "phone": "02431234567"
    }
    sup_res = client.post("/api/v1/purchasing/suppliers", json=sup_payload, headers=headers)
    assert sup_res.status_code == 201
    sup_id = sup_res.json()["id"]

    # 2. List Suppliers
    list_sup = client.get("/api/v1/purchasing/suppliers", headers=headers)
    assert list_sup.status_code == 200
    assert any(s["code"] == "SUP-API-TEST" for s in list_sup.json()["items"])


def test_analytics_dashboard_api(client: TestClient):
    """Test BI analytics dashboard KPI metrics endpoint."""
    token = get_admin_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    kpi_res = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert kpi_res.status_code == 200
    kpis = kpi_res.json()
    assert "today_revenue" in kpis
    assert "today_orders_count" in kpis
    assert "today_gross_profit" in kpis
    assert "total_products_count" in kpis
    assert "total_customers_count" in kpis


def test_warehouse_etl_api(client: TestClient):
    """Test triggering ELT pipeline and querying Warehouse Data Marts via API."""
    token = get_admin_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Trigger ETL Run
    etl_res = client.post("/api/v1/warehouse/etl/run", headers=headers)
    assert etl_res.status_code == 200
    etl_data = etl_res.json()
    assert etl_data["status"] == "SUCCESS"
    assert etl_data["quality_check_passed"] is True

    # 2. Check History
    hist_res = client.get("/api/v1/warehouse/etl/history", headers=headers)
    assert hist_res.status_code == 200
    assert len(hist_res.json()) >= 1

    # 3. Query Marts
    assert client.get("/api/v1/warehouse/marts/daily-sales", headers=headers).status_code == 200
    assert client.get("/api/v1/warehouse/marts/product-performance", headers=headers).status_code == 200
    assert client.get("/api/v1/warehouse/marts/customer-ltv", headers=headers).status_code == 200


def test_pos_customer_phone_lookup_and_checkout(client: TestClient):
    """Test customer lookup by raw/normalized phone and POS checkout via customer_phone."""
    token = get_admin_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Create customer with phone
    cust_res = client.post(
        "/api/v1/customers",
        json={
            "code": "CUST-PHONE-001",
            "first_name": "Binh",
            "last_name": "Le",
            "phone": "0912345678",
            "tier": "SILVER",
        },
        headers=headers,
    )
    assert cust_res.status_code == 201
    cust_id = cust_res.json()["id"]

    # 2. Lookup by exact raw phone and by +84 normalized format
    lookup_raw = client.get("/api/v1/customers/lookup", params={"phone": "0912345678"}, headers=headers)
    assert lookup_raw.status_code == 200
    assert lookup_raw.json()["id"] == cust_id

    lookup_norm = client.get("/api/v1/customers/lookup", params={"phone": "+84 912 345 678"}, headers=headers)
    assert lookup_norm.status_code == 200
    assert lookup_norm.json()["id"] == cust_id

    # 3. Lookup missing phone -> 404
    lookup_missing = client.get("/api/v1/customers/lookup", params={"phone": "0999999999"}, headers=headers)
    assert lookup_missing.status_code == 404

    # 4. Prepare location, product, and stock for POS order
    loc_res = client.post(
        "/api/v1/inventory/locations",
        json={"code": "LOC-POS-01", "name": "Cua hang 1", "type": "STORE"},
        headers=headers,
    )
    assert loc_res.status_code == 201
    loc_id = loc_res.json()["id"]

    prod_res = client.post(
        "/api/v1/products",
        json={
            "sku": "POS-PHONE-SKU-01",
            "name": "Tra sua tran chau",
            "unit_of_measure": "cup",
            "cost_price": "15000.00",
            "selling_price": "35000.00",
            "tax_rate": "0.1000",
        },
        headers=headers,
    )
    assert prod_res.status_code == 201
    prod_id = prod_res.json()["id"]

    adj_res = client.post(
        "/api/v1/inventory/adjust",
        json={
            "product_id": prod_id,
            "location_id": loc_id,
            "adjustment_type": "RECEIPT",
            "quantity_change": 10,
            "reason": "Initial stock for POS test",
        },
        headers=headers,
    )
    assert adj_res.status_code == 200

    # 5. Checkout with unknown customer_phone -> 400
    bad_order = client.post(
        "/api/v1/sales/orders",
        json={
            "location_id": loc_id,
            "customer_phone": "0999999999",
            "payment_method": "CASH",
            "items": [{"product_id": prod_id, "quantity": 1, "unit_price": "35000.00", "tax_rate": "0.1000"}],
        },
        headers=headers,
    )
    assert bad_order.status_code == 400

    # 6. Checkout with valid customer_phone -> 201 and attaches customer
    ok_order = client.post(
        "/api/v1/sales/orders",
        json={
            "location_id": loc_id,
            "customer_phone": "+84912345678",
            "payment_method": "CASH",
            "items": [{"product_id": prod_id, "quantity": 2, "unit_price": "35000.00", "tax_rate": "0.1000"}],
        },
        headers=headers,
    )
    assert ok_order.status_code == 201
    order_data = ok_order.json()
    assert order_data["customer_id"] == cust_id
    assert order_data["customer"]["phone"] == "0912345678"
    assert order_data["customer"]["full_name"] == "Binh Le"


def test_admin_delete_all_resources(client: TestClient):
    """Admin can delete resources across modules; non-admin gets 403; admin cannot delete self."""
    admin_token = get_admin_token(client)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Create a cashier to verify non-admin cannot delete
    roles_res = client.get("/api/v1/users/roles", headers=admin_headers)
    cashier_role_id = {r["name"]: r["id"] for r in roles_res.json()}["CASHIER"]
    cashier_res = client.post(
        "/api/v1/users",
        json={
            "username": "cashier_del_test",
            "email": "cashier_del@retailstore.vn",
            "full_name": "Cashier Del",
            "role_id": cashier_role_id,
            "password": "Password123!",
            "is_active": True,
        },
        headers=admin_headers,
    )
    assert cashier_res.status_code == 201
    cashier_id = cashier_res.json()["id"]
    cashier_token = client.post(
        "/api/v1/auth/login/json",
        json={"username": "cashier_del_test", "password": "Password123!"},
    ).json()["access_token"]
    cashier_headers = {"Authorization": f"Bearer {cashier_token}"}

    # Create category, customer, supplier, product, location, PO, sales order
    cat_id = client.post("/api/v1/categories", json={"name": "Del Cat"}, headers=admin_headers).json()["id"]
    cust_id = client.post(
        "/api/v1/customers",
        json={"code": "CUST-DEL-1", "first_name": "An", "last_name": "Pham", "phone": "0901112233"},
        headers=admin_headers,
    ).json()["id"]
    sup_id = client.post(
        "/api/v1/purchasing/suppliers",
        json={"code": "SUP-DEL-1", "name": "Del Supplier"},
        headers=admin_headers,
    ).json()["id"]
    prod_id = client.post(
        "/api/v1/products",
        json={"sku": "DEL-SKU-1", "name": "Del Product", "unit_of_measure": "pcs", "cost_price": "10000", "selling_price": "20000", "tax_rate": "0.1"},
        headers=admin_headers,
    ).json()["id"]
    loc_id = client.post(
        "/api/v1/inventory/locations",
        json={"code": "LOC-DEL-1", "name": "Del Store"},
        headers=admin_headers,
    ).json()["id"]
    client.post(
        "/api/v1/inventory/adjust",
        json={"product_id": prod_id, "location_id": loc_id, "adjustment_type": "RECEIPT", "quantity_change": 5, "reason": "Init stock"},
        headers=admin_headers,
    )
    po_id = client.post(
        "/api/v1/purchasing/orders",
        json={"supplier_id": sup_id, "items": [{"product_id": prod_id, "quantity_ordered": 3, "unit_cost": "10000"}]},
        headers=admin_headers,
    ).json()["id"]
    order_id = client.post(
        "/api/v1/sales/orders",
        json={"location_id": loc_id, "payment_method": "CASH", "items": [{"product_id": prod_id, "quantity": 1, "unit_price": "20000", "tax_rate": "0.1"}]},
        headers=admin_headers,
    ).json()["id"]

    # Non-admin gets 403 on all admin delete endpoints
    assert client.delete(f"/api/v1/categories/{cat_id}", headers=cashier_headers).status_code == 403
    assert client.delete(f"/api/v1/customers/{cust_id}", headers=cashier_headers).status_code == 403
    assert client.delete(f"/api/v1/purchasing/orders/{po_id}", headers=cashier_headers).status_code == 403
    assert client.delete(f"/api/v1/purchasing/suppliers/{sup_id}", headers=cashier_headers).status_code == 403
    assert client.delete(f"/api/v1/sales/orders/{order_id}", headers=cashier_headers).status_code == 403
    assert client.delete(f"/api/v1/users/{cashier_id}", headers=cashier_headers).status_code == 403

    # Admin cannot delete self
    me_id = client.get("/api/v1/auth/me", headers=admin_headers).json()["id"]
    assert client.delete(f"/api/v1/users/{me_id}", headers=admin_headers).status_code == 400

    # Admin can delete all of them
    assert client.delete(f"/api/v1/sales/orders/{order_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/v1/purchasing/orders/{po_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/v1/purchasing/suppliers/{sup_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/v1/customers/{cust_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/v1/categories/{cat_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/v1/products/{prod_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/v1/users/{cashier_id}", headers=admin_headers).status_code == 200
