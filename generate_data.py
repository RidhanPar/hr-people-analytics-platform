"""
Generates synthetic HR employee and budget data for a Baltic logistics company.
Run once before launching the app: python generate_data.py
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random, os

random.seed(42)
np.random.seed(42)

DEPARTMENTS = {
    "Operations":        {"budget": 45, "roles": ["Courier", "Warehouse Operator", "Logistics Coordinator", "Route Planner", "Shift Supervisor"]},
    "Technology":        {"budget": 20, "roles": ["Software Engineer", "Data Analyst", "DevOps Engineer", "IT Support Specialist", "QA Engineer"]},
    "Customer Service":  {"budget": 25, "roles": ["Customer Care Agent", "Team Lead", "Quality Analyst", "CX Specialist"]},
    "Finance":           {"budget": 10, "roles": ["Financial Analyst", "Accountant", "Controller", "Finance Manager"]},
    "People & Culture":  {"budget": 8,  "roles": ["HR Business Partner", "Talent Acquisition Specialist", "HR Coordinator", "L&D Specialist"]},
    "Sales":             {"budget": 12, "roles": ["Account Manager", "Business Development Manager", "Sales Coordinator"]},
}

LOCATIONS       = ["Riga", "Tallinn", "Vilnius", "Marupe", "Tartu"]
LOC_WEIGHTS     = [0.35, 0.25, 0.20, 0.15, 0.05]
EXIT_REASONS    = ["Resignation", "Contract End", "Redundancy", "Performance", "Relocation"]
EXIT_WEIGHTS    = [0.50, 0.20, 0.15, 0.10, 0.05]
SALARY_RANGES   = {
    "Operations": (1200, 2500), "Technology": (2000, 4500),
    "Customer Service": (1300, 2200), "Finance": (2000, 3500),
    "People & Culture": (1800, 3200), "Sales": (1500, 3500),
}

def rdate(start, end):
    return start + timedelta(days=random.randint(0, max((end - start).days, 1)))

def generate_employees():
    records, emp_id = [], 1001
    start, end = datetime(2020, 1, 1), datetime(2026, 6, 1)
    for dept, info in DEPARTMENTS.items():
        for _ in range(int(info["budget"] * 3.2)):
            hire = rdate(start, end)
            tth  = random.randint(10, 90)
            sal  = random.randint(*SALARY_RANGES[dept])
            exited = random.random() < 0.25
            exit_date = exit_reason = None
            if exited and hire < datetime(2025, 6, 1):
                earliest = hire + timedelta(days=90)
                if earliest < end:
                    exit_date   = rdate(earliest, end)
                    exit_reason = np.random.choice(EXIT_REASONS, p=EXIT_WEIGHTS)
                else:
                    exited = False
            is_active = not exited or exit_date is None
            ob_complete = random.random() > (0.05 if is_active else 0.20)
            records.append({
                "employee_id":           f"EMP{emp_id:04d}",
                "department":            dept,
                "role":                  random.choice(info["roles"]),
                "location":              np.random.choice(LOCATIONS, p=LOC_WEIGHTS),
                "hire_date":             hire.strftime("%Y-%m-%d"),
                "exit_date":             exit_date.strftime("%Y-%m-%d") if exit_date else None,
                "exit_reason":           exit_reason,
                "status":                "Active" if is_active else "Exited",
                "gross_salary_eur":      sal,
                "time_to_hire_days":     tth,
                "job_opening_date":      (hire - timedelta(days=tth)).strftime("%Y-%m-%d"),
                "onboarding_complete":   ob_complete,
                "onboarding_tasks_done": 5 if ob_complete else random.randint(0, 4),
                "onboarding_tasks_total": 5,
            })
            emp_id += 1
    return pd.DataFrame(records)

def generate_budget(emp):
    # Plan headcount tracks each department's actual month-end headcount,
    # with a small seasonal/planning wiggle so BvA variances stay realistic
    # (a few departments flag, most stay within threshold) rather than 0.
    emp = emp.copy()
    emp["hire_date"] = pd.to_datetime(emp["hire_date"])
    emp["exit_date"] = pd.to_datetime(emp["exit_date"])
    records = []
    months = pd.date_range("2024-07-01", periods=24, freq="MS")
    for i, date in enumerate(months):
        me = date + pd.offsets.MonthEnd(0)
        seasonal = 1.0 + 0.05 * np.sin((i + 3) * np.pi / 6)
        for dept in DEPARTMENTS:
            actual_hc = len(emp[(emp["department"] == dept) &
                                (emp["hire_date"] <= me) &
                                (emp["exit_date"].isna() | (emp["exit_date"] > me))])
            records.append({"month": date.strftime("%Y-%m"), "department": dept,
                            "headcount_budget": max(1, int(round(actual_hc * seasonal)))})
    return pd.DataFrame(records)

if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    emp = generate_employees()
    emp.to_csv("data/employees.csv", index=False)
    generate_budget(emp).to_csv("data/budget.csv", index=False)
    print("Data generated successfully in data/")
