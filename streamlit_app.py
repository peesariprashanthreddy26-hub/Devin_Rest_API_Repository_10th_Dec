"""Streamlit UI for the Employee Management API.

Run the backend first:  uvicorn app.main:app
Then start this UI:    streamlit run streamlit_app.py
"""

import requests
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Employee Management", page_icon="👥", layout="wide")

DEFAULT_API_URL = "http://localhost:8000"

st.title("👥 Employee Management")

# --- Sidebar: API connection ---
with st.sidebar:
    st.header("API Connection")
    api_url = st.text_input("FastAPI base URL", value=DEFAULT_API_URL).rstrip("/")
    try:
        health = requests.get(f"{api_url}/", timeout=3)
        api_ok = health.status_code == 200
    except requests.RequestException:
        api_ok = False
    if api_ok:
        st.success("API connected")
        st.markdown(f"[API docs]({api_url}/docs)")
    else:
        st.error(f"Cannot reach API at {api_url}")
        st.caption("Start it with: `uvicorn app.main:app`")


def api_error(resp: requests.Response) -> None:
    """Show a friendly error for a non-2xx API response."""
    try:
        detail = resp.json().get("detail", resp.text)
    except ValueError:
        detail = resp.text
    st.error(f"API error {resp.status_code}: {detail}")


def fetch_employees() -> list[dict]:
    resp = requests.get(f"{api_url}/employees", timeout=5)
    resp.raise_for_status()
    return resp.json()


tab_list, tab_add, tab_manage = st.tabs(["📋 All Employees", "➕ Add Employee", "✏️ Manage Employee"])

# --- Tab 1: list all employees ---
with tab_list:
    col_refresh, _ = st.columns([1, 5])
    if col_refresh.button("🔄 Refresh"):
        st.rerun()
    if not api_ok:
        st.warning("API is not reachable.")
    else:
        try:
            employees = fetch_employees()
        except requests.RequestException as e:
            st.error(f"Failed to load employees: {e}")
            employees = None
        if employees is not None:
            if employees:
                df = pd.DataFrame(employees)[["id", "name", "email", "department", "role", "salary", "age"]]
                st.dataframe(df, use_container_width=True, hide_index=True)
                st.caption(f"{len(employees)} employee(s)")
            else:
                st.info("No employees yet — add one in the next tab.")

# --- Tab 2: add an employee ---
with tab_add:
    with st.form("add_employee", clear_on_submit=True):
        st.subheader("New employee")
        c1, c2 = st.columns(2)
        name = c1.text_input("Name *")
        email = c2.text_input("Email *")
        department = c1.text_input("Department *")
        role = c2.text_input("Role *")
        salary = c1.number_input("Salary *", min_value=0.0, step=1000.0, format="%.2f")
        age = c2.number_input("Age *", min_value=18, max_value=100, value=30, step=1)
        submitted = st.form_submit_button("Add employee", type="primary")
    if submitted:
        if not all([name, email, department, role]) or salary <= 0:
            st.error("All fields are required and salary must be greater than 0.")
        else:
            payload = {
                "name": name,
                "email": email,
                "department": department,
                "role": role,
                "salary": salary,
                "age": int(age),
            }
            try:
                resp = requests.post(f"{api_url}/employees", json=payload, timeout=5)
            except requests.RequestException as e:
                st.error(f"Request failed: {e}")
            else:
                if resp.status_code == 201:
                    st.success(f"Employee #{resp.json()['id']} created.")
                elif resp.status_code == 422:
                    api_error(resp)
                else:
                    api_error(resp)

# --- Tab 3: view / update / delete one employee ---
with tab_manage:
    if not api_ok:
        st.warning("API is not reachable.")
    else:
        try:
            employees = fetch_employees()
        except requests.RequestException as e:
            st.error(f"Failed to load employees: {e}")
            employees = []
        if not employees:
            st.info("No employees to manage.")
        else:
            options = {f"#{e['id']} — {e['name']} ({e['role']})": e["id"] for e in employees}
            selected = st.selectbox("Select employee", list(options.keys()))
            emp_id = options[selected]

            resp = requests.get(f"{api_url}/employees/{emp_id}", timeout=5)
            if resp.status_code != 200:
                api_error(resp)
            else:
                emp = resp.json()
                with st.form("update_employee"):
                    st.subheader(f"Employee #{emp['id']}")
                    c1, c2 = st.columns(2)
                    u_name = c1.text_input("Name", value=emp["name"])
                    u_email = c2.text_input("Email", value=emp["email"])
                    u_department = c1.text_input("Department", value=emp["department"])
                    u_role = c2.text_input("Role", value=emp["role"])
                    u_salary = c1.number_input("Salary", value=float(emp["salary"]), min_value=0.0, step=1000.0, format="%.2f")
                    u_age = c2.number_input("Age", value=int(emp["age"]), min_value=18, max_value=100, step=1)
                    c_save, c_delete = st.columns([1, 1])
                    saved = c_save.form_submit_button("💾 Save changes", type="primary")
                    deleted = c_delete.form_submit_button("🗑️ Delete employee")

                if saved:
                    payload = {
                        "name": u_name,
                        "email": u_email,
                        "department": u_department,
                        "role": u_role,
                        "salary": u_salary,
                        "age": int(u_age),
                    }
                    try:
                        r = requests.put(f"{api_url}/employees/{emp_id}", json=payload, timeout=5)
                    except requests.RequestException as e:
                        st.error(f"Request failed: {e}")
                    else:
                        if r.status_code == 200:
                            st.success("Employee updated.")
                            st.rerun()
                        else:
                            api_error(r)

                if deleted:
                    try:
                        r = requests.delete(f"{api_url}/employees/{emp_id}", timeout=5)
                    except requests.RequestException as e:
                        st.error(f"Request failed: {e}")
                    else:
                        if r.status_code == 204:
                            st.success(f"Employee #{emp_id} deleted.")
                            st.rerun()
                        else:
                            api_error(r)
