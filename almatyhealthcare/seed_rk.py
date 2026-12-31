# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe
from frappe.utils import today, add_years


def run():
    company = frappe.db.get_value("Company", {}, "name") or "AlmatyHealthcare"
    dept = frappe.db.get_value("Medical Department", {}, "name") or "Терапия"

    receivable_acc = frappe.db.get_value("Company", company, "default_receivable_account") or frappe.db.get_value(
        "Account", {"company": company, "account_type": "Receivable", "is_group": 0}, "name"
    )
    expense_acc = frappe.db.get_value("Company", company, "default_expense_account") or frappe.db.get_value(
        "Account", {"company": company, "root_type": "Expense", "is_group": 0}, "name"
    )
    if not frappe.db.exists("Company", company) or not receivable_acc or not expense_acc:
            print("Company or Accounts not ready yet. Skipping RK seed until Setup Wizard completes.")
            return

    # 1. СТРАХОВАНИЕ И ОСМС (РК)
    payors = [
        {"name": "ФСМС (ОСМС / ГОБМП)", "abbr": "FSMS"},
        {"name": "Interteach (ДМС)", "abbr": "ITD"},
        {"name": "Евразия (ДМС)", "abbr": "EVR"},
    ]
    for p in payors:
        if not frappe.db.exists("Insurance Payor", p["name"]):
            doc = frappe.get_doc({
                "doctype": "Insurance Payor",
                "insurance_payor_name": p["name"],
                "abbr": p["abbr"],
                "company": company,
                "claims_receivable_accounts": [{"company": company, "account": receivable_acc}],
                "rejected_claims_expense_accounts": [{"company": company, "account": expense_acc}],
            })
            doc.insert(ignore_permissions=True)

    # Договор с ФСМС
    if not frappe.db.exists("Insurance Payor Contract", {"insurance_payor": "ФСМС (ОСМС / ГОБМП)"}):
        c = frappe.get_doc({
            "doctype": "Insurance Payor Contract",
            "insurance_payor": "ФСМС (ОСМС / ГОБМП)",
            "start_date": today(),
            "end_date": add_years(today(), 1),
            "is_active": 1,
            "default_coverage": 100,
            "company": company,
        })
        c.insert(ignore_permissions=True)
        c.submit()

    # Полис ОСМС для тестового пациента
    patient = frappe.db.get_value("Patient", {}, "name")
    if patient and not frappe.db.exists("Patient Insurance Policy", {"patient": patient}):
        pol = frappe.get_doc({
            "doctype": "Patient Insurance Policy",
            "patient": patient,
            "insurance_payor": "ФСМС (ОСМС / ГОБМП)",
            "policy_number": "OSMS-KZ-2026-0001",
            "policy_expiry_date": add_years(today(), 1),
        })
        pol.insert(ignore_permissions=True)
        pol.submit()

    # 2. ХИРУРГИЯ / ОПЕРБЛОК (по тарификатору медуслуг РК)
    procedures = [
        {"code": "Z01.001", "name": "Первичная хирургическая обработка раны (ПХО)", "rate": 15000},
        {"code": "Z02.014", "name": "Аппендэктомия (лапароскопическая)", "rate": 185000},
        {"code": "Z03.022", "name": "Холецистэктомия лапароскопическая", "rate": 240000},
        {"code": "Z04.008", "name": "Грыжесечение (паховая / пупочная грыжа)", "rate": 160000},
    ]
    for pr in procedures:
        if not frappe.db.exists("Clinical Procedure Template", pr["name"]):
            tpl = frappe.get_doc({
                "doctype": "Clinical Procedure Template",
                "template": pr["name"],
                "description": pr["name"],
                "item_code": pr["code"],
                "item_group": "Services",
                "medical_department": dept,
                "is_billable": 1,
                "item": pr["code"] if frappe.db.exists("Item", pr["code"]) else None,
                "rate": pr["rate"],
            })
            if frappe.db.exists("Item", pr["code"]):
                tpl.db_insert()
                frappe.db.set_value("Clinical Procedure Template", tpl.name, "item", pr["code"])
            else:
                tpl.insert(ignore_permissions=True)

    # 3. РЕАБИЛИТАЦИЯ И ФИЗИОТЕРАПИЯ (стандарты мед. реабилитации РК)
    therapies = [
        {"code": "R01.001", "name": "Лечебная физкультура (ЛФК индивидуальная)", "mins": 45, "rate": 6000},
        {"code": "R01.002", "name": "Лечебный массаж (классический)", "mins": 30, "rate": 7500},
        {"code": "R02.010", "name": "Электрофорез лекарственный", "mins": 20, "rate": 4000},
        {"code": "R02.015", "name": "Магнитотерапия низкочастотная", "mins": 20, "rate": 4500},
    ]
    for th in therapies:
        if not frappe.db.exists("Therapy Type", th["name"]):
            tt = frappe.get_doc({
                "doctype": "Therapy Type",
                "therapy_type": th["name"],
                "item_code": th["code"],
                "item_name": th["name"],
                "item_group": "Services",
                "medical_department": dept,
                "default_duration": th["mins"],
                "is_billable": 1,
                "item": th["code"] if frappe.db.exists("Item", th["code"]) else None,
                "rate": th["rate"],
            })
            if frappe.db.exists("Item", th["code"]):
                tt.db_insert()
                frappe.db.set_value("Therapy Type", tt.name, "item", th["code"])
            else:
                tt.insert(ignore_permissions=True)

    frappe.db.commit()
    print("RK Healthcare master data seeded successfully!")
