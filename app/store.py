"""In-memory storage for employees."""

from typing import Dict, List, Optional

from .models import Employee, EmployeeCreate, EmployeeUpdate


class EmployeeStore:
    """Simple in-memory CRUD store keyed by employee id."""

    def __init__(self) -> None:
        self._employees: Dict[int, Employee] = {}
        self._next_id: int = 1

    def list(self) -> List[Employee]:
        return list(self._employees.values())

    def get(self, employee_id: int) -> Optional[Employee]:
        return self._employees.get(employee_id)

    def create(self, data: EmployeeCreate) -> Employee:
        employee = Employee(id=self._next_id, **data.model_dump())
        self._employees[employee.id] = employee
        self._next_id += 1
        return employee

    def update(self, employee_id: int, data: EmployeeUpdate) -> Optional[Employee]:
        employee = self._employees.get(employee_id)
        if employee is None:
            return None
        updated = employee.model_copy(update=data.model_dump(exclude_unset=True))
        self._employees[employee_id] = updated
        return updated

    def delete(self, employee_id: int) -> bool:
        return self._employees.pop(employee_id, None) is not None

    def clear(self) -> None:
        self._employees.clear()
        self._next_id = 1
