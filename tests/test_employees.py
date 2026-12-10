"""Unit tests for the Employee Management API."""

import pytest
from fastapi.testclient import TestClient

from app.main import app, store


@pytest.fixture()
def client():
    store.clear()
    with TestClient(app) as c:
        yield c
    store.clear()


@pytest.fixture()
def sample_employee():
    return {
        "name": "Ada Lovelace",
        "email": "ada@example.com",
        "department": "Engineering",
        "role": "Software Engineer",
        "salary": 75000.0,
        "age": 30,
    }


def test_health_check(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["docs"] == "/docs"


def test_create_employee(client, sample_employee):
    response = client.post("/employees", json=sample_employee)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["name"] == sample_employee["name"]
    assert body["email"] == sample_employee["email"]


def test_get_employee(client, sample_employee):
    created = client.post("/employees", json=sample_employee).json()
    response = client.get(f"/employees/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_employee_not_found(client):
    response = client.get("/employees/999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_list_employees(client, sample_employee):
    assert client.get("/employees").json() == []
    client.post("/employees", json=sample_employee)
    client.post("/employees", json={**sample_employee, "email": "grace@example.com"})
    employees = client.get("/employees").json()
    assert len(employees) == 2
    assert {e["email"] for e in employees} == {"ada@example.com", "grace@example.com"}


def test_update_employee(client, sample_employee):
    created = client.post("/employees", json=sample_employee).json()
    response = client.put(
        f"/employees/{created['id']}",
        json={"role": "Staff Engineer", "salary": 95000.0},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["role"] == "Staff Engineer"
    assert body["salary"] == 95000.0
    assert body["name"] == sample_employee["name"]


def test_update_employee_not_found(client):
    response = client.put("/employees/999", json={"role": "Manager"})
    assert response.status_code == 404


def test_delete_employee(client, sample_employee):
    created = client.post("/employees", json=sample_employee).json()
    assert client.delete(f"/employees/{created['id']}").status_code == 204
    assert client.get(f"/employees/{created['id']}").status_code == 404


def test_delete_employee_not_found(client):
    assert client.delete("/employees/999").status_code == 404


@pytest.mark.parametrize(
    "payload_override",
    [
        {"email": "not-an-email"},
        {"salary": -100},
        {"salary": 0},
        {"age": 17},
        {"age": 101},
        {"name": ""},
    ],
    ids=["invalid-email", "negative-salary", "zero-salary", "underage", "overage", "empty-name"],
)
def test_create_employee_validation_errors(client, sample_employee, payload_override):
    response = client.post("/employees", json={**sample_employee, **payload_override})
    assert response.status_code == 422


def test_create_employee_missing_fields(client):
    response = client.post("/employees", json={"name": "Incomplete"})
    assert response.status_code == 422


def test_update_employee_validation_error(client, sample_employee):
    created = client.post("/employees", json=sample_employee).json()
    response = client.put(f"/employees/{created['id']}", json={"email": "bad-email"})
    assert response.status_code == 422


def test_openapi_docs_available(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    openapi = client.get("/openapi.json").json()
    assert "/employees" in openapi["paths"]
    assert "/employees/{employee_id}" in openapi["paths"]
