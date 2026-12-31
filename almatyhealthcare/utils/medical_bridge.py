# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe

def on_sales_invoice_submit(doc, method=None):
    if "healthcare" not in frappe.get_installed_apps():
        return

    if float(doc.get("total_insurance_coverage_amount") or 0) > 0:
        return

    practitioner = doc.get("ref_practitioner")
    if not practitioner:
        return

    employee = frappe.db.get_value("Healthcare Practitioner", practitioner, "employee")
    if not employee:
        return

    raw_percent = frappe.db.get_value("Healthcare Practitioner", practitioner, "custom_commission_percent")
    commission_percent = 0.0 if raw_percent is None else float(raw_percent)
    
    bonus_amount = float(doc.net_total) * (commission_percent / 100.0)
    if bonus_amount <= 0:
        return

    if frappe.db.exists("Salary Component", "Doctor Service Bonus"):
        add_sal = frappe.get_doc({
            "doctype": "Additional Salary",
            "employee": employee,
            "salary_component": "Doctor Service Bonus",
            "amount": round(bonus_amount, 2),
            "payroll_date": doc.posting_date,
            "company": doc.company,
            "overwrite_salary_structure_amount": 0,
            "ref_doctype": "Sales Invoice",
            "ref_docname": doc.name
        })
        add_sal.insert(ignore_permissions=True)
        add_sal.submit()

def on_sales_invoice_cancel(doc, method=None):
    # Ищем все проведенные бонусы, привязанные к этому счету, и отменяем их
    bonuses = frappe.get_all(
        "Additional Salary",
        filters={
            "ref_doctype": "Sales Invoice",
            "ref_docname": doc.name,
            "salary_component": "Doctor Service Bonus",
            "docstatus": 1
        },
        pluck="name"
    )
    for bonus_name in bonuses:
        add_sal = frappe.get_doc("Additional Salary", bonus_name)
        add_sal.flags.ignore_permissions = True
        add_sal.cancel()
