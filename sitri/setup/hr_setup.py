import frappe
import json

def onboard_koya_staff_v2(staff_rows):
    def resolve_structure(department=None, designation=None, grade=None):
        if grade == "Executive":
            return "Executive - KLL"

        if department in ["Finance - KLL", "Treasury - KLL"]:
            return "Finance & Treasury - KLL"

        if department in ["Operations - KLL", "Settlement Ops - KLL", "Reconciliation - KLL"]:
            return "Operations - KLL"

        if department in ["Engineering - KLL", "Backend - KLL", "Frontend - KLL", "DevOps - KLL", "Data - KLL"]:
            return "Engineering - KLL"

        if department in ["Customer Support - KLL", "Support - KLL"]:
            return "Support - KLL"

        if grade == "Specialist":
            return "Engineering - KLL"

        if grade in ["Management", "Officer"]:
            return "Operations - KLL"

        if grade in ["Associate", "Support Staff"]:
            return "Support - KLL"

        return "Operations - KLL"

    created = []

    for row in staff_rows:
        employee_name = f'{row["first_name"]} {row["last_name"]}'.strip()

        employee_id = frappe.db.exists(
            "Employee",
            {"employee_name": employee_name, "company": "Koya Labs Limited"}
        )

        if not employee_id:
            emp = frappe.get_doc({
                "doctype": "Employee",
                "first_name": row["first_name"],
                "last_name": row["last_name"],
                "employee_name": employee_name,
                "gender": row["gender"],
                "date_of_birth": row["date_of_birth"],
                "date_of_joining": row["date_of_joining"],
                "status": row.get("status", "Active"),
                "company": "Koya Labs Limited",
                "department": row["department"],
                "employment_type": row["employment_type"],
                "designation": row["designation"],
                "grade": row["grade"],
                "reports_to": row.get("reports_to"),
                "company_email": row["company_email"],
                "personal_email": row.get("personal_email"),
                "prefered_contact_email": "Company Email" if row.get("company_email") else "Personal Email",
                "cell_number": row["cell_number"],
                "holiday_list": row.get("holiday_list", "koya kenya 2026"),
                "default_shift": row.get("default_shift", "General Shift"),
                "salary_mode": row.get("salary_mode", "Bank"),
                "payroll_cost_center": row["payroll_cost_center"],
                "bank_name": row.get("bank_name"),
                "bank_ac_no": row.get("bank_ac_no")
            })
            emp.insert(ignore_permissions=True)
            frappe.db.commit()
            employee_id = emp.name

        structure = row.get("salary_structure") or resolve_structure(
            department=row["department"],
            designation=row["designation"],
            grade=row["grade"],
        )

        assignment_id = frappe.db.exists(
            "Salary Structure Assignment",
            {
                "employee": employee_id,
                "salary_structure": structure,
                "from_date": row["date_of_joining"]
            }
        )

        if not assignment_id:
            ssa = frappe.get_doc({
                "doctype": "Salary Structure Assignment",
                "employee": employee_id,
                "salary_structure": structure,
                "from_date": row["date_of_joining"],
                "income_tax_slab": row.get("income_tax_slab", "Kenya PAYE TEST 2026 - KLL"),
                "company": "Koya Labs Limited",
                "payroll_payable_account": "2120 - Payroll Payable - KLL",
                "currency": "KES",
                "base": row["base"],
                "variable": row.get("variable", 0)
            })
            ssa.insert(ignore_permissions=True)
            frappe.db.commit()
            assignment_id = ssa.name

        created.append({
            "employee": employee_id,
            "employee_name": employee_name,
            "salary_structure": structure,
            "assignment": assignment_id,
            "base": row["base"]
        })

    return created
def onboard_sample_staff():
    staff_rows = [
        {
            "first_name": "Brian",
            "last_name": "Ops",
            "gender": "Male",
            "date_of_birth": "1993-03-04",
            "date_of_joining": "2026-02-01",
            "department": "Operations - KLL",
            "designation": "Operations Manager",
            "grade": "Management",
            "employment_type": "Full Time",
            "company_email": "brian.ops@koyabank.com",
            "cell_number": "0700000002",
            "payroll_cost_center": "Operations - KLL",
            "bank_name": "NCBA",
            "bank_ac_no": "0000000002",
            "base": 140000
        },
        {
            "first_name": "Amina",
            "last_name": "Support",
            "gender": "Female",
            "date_of_birth": "1998-09-09",
            "date_of_joining": "2026-02-01",
            "department": "Customer Support - KLL",
            "designation": "Customer Support Agent",
            "grade": "Associate",
            "employment_type": "Full Time",
            "company_email": "amina.support@koyabank.com",
            "cell_number": "0700000003",
            "payroll_cost_center": "Support - KLL",
            "bank_name": "KCB",
            "bank_ac_no": "0000000003",
            "base": 65000
        }
    ]
    return onboard_koya_staff_v2(staff_rows)

def create_income_tax_slab_from_config(config_json):
    config = json.loads(config_json)

    slab_name = config["name"]
    existing = frappe.db.exists("Income Tax Slab", slab_name)
    if existing:
        return {"status": "exists", "name": existing}

    doc = frappe.get_doc({
        "doctype": "Income Tax Slab",
        "name": slab_name,
        "effective_from": config["effective_from"],
        "company": config["company"],
        "currency": config.get("currency", "KES"),
        "standard_tax_exemption_amount": config.get("standard_tax_exemption_amount", 0),
        "allow_tax_exemption": config.get("allow_tax_exemption", 0),
        "tax_relief_limit": config.get("tax_relief_limit", 0),
    })

    for row in config.get("slabs", []):
        doc.append("slabs", {
            "from_amount": row["from_amount"],
            "to_amount": row["to_amount"],
            "percent_deduction": row["percent_deduction"],
            "condition": row.get("condition")
        })

    for row in config.get("other_taxes_and_charges", []):
        doc.append("other_taxes_and_charges", {
            "description": row["description"],
            "percent": row["percent"],
            "min_taxable_income": row.get("min_taxable_income", 0),
            "max_taxable_income": row.get("max_taxable_income", 0),
        })

    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"status": "created", "name": doc.name}


def replace_income_tax_slab_on_assignments(old_slab, new_slab, company="Koya Labs Limited"):
    assignments = frappe.get_all(
        "Salary Structure Assignment",
        filters={
            "company": company,
            "income_tax_slab": old_slab
        },
        fields=["name", "employee", "employee_name", "income_tax_slab"]
    )

    updated = []

    for row in assignments:
        doc = frappe.get_doc("Salary Structure Assignment", row["name"])
        doc.income_tax_slab = new_slab
        doc.save(ignore_permissions=True)
        updated.append({
            "name": doc.name,
            "employee": doc.employee,
            "employee_name": doc.employee_name,
            "income_tax_slab": doc.income_tax_slab
        })

    frappe.db.commit()
    return updated


def get_assignments_using_tax_slab(slab_name, company="Koya Labs Limited"):
    return frappe.get_all(
        "Salary Structure Assignment",
        filters={
            "company": company,
            "income_tax_slab": slab_name
        },
        fields=[
            "name",
            "employee",
            "employee_name",
            "salary_structure",
            "income_tax_slab",
            "from_date",
            "base",
            "variable"
        ],
        order_by="creation desc"
    )
def create_kenya_paye_2026_final():
    slab_name = "Kenya PAYE Final 2026 - KLL"

    if frappe.db.exists("Income Tax Slab", slab_name):
        return {"status": "exists", "name": slab_name}

    doc = frappe.get_doc({
        "doctype": "Income Tax Slab",
        "name": slab_name,
        "effective_from": "2026-01-01",
        "company": "Koya Labs Limited",
        "currency": "KES",
        "standard_tax_exemption_amount": 2400,
        "allow_tax_exemption": 0,
        "tax_relief_limit": 2400,
    })

    doc.append("slabs", {
        "from_amount": 0,
        "to_amount": 24000,
        "percent_deduction": 10
    })
    doc.append("slabs", {
        "from_amount": 24000.01,
        "to_amount": 32333,
        "percent_deduction": 25
    })
    doc.append("slabs", {
        "from_amount": 32333.01,
        "to_amount": 500000,
        "percent_deduction": 30
    })
    doc.append("slabs", {
        "from_amount": 500000.01,
        "to_amount": 800000,
        "percent_deduction": 32.5
    })
    doc.append("slabs", {
        "from_amount": 800000.01,
        "to_amount": 999999999,
        "percent_deduction": 35
    })

    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"status": "created", "name": doc.name}

def onboard_staff_from_json(staff_rows_json):
    staff_rows = json.loads(staff_rows_json)
    return onboard_koya_staff_v2(staff_rows)
