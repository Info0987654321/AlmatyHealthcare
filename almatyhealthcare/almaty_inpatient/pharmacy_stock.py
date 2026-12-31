# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe
from frappe import _

def set_department_warehouse(doc, method=None):
    """Автоподстановка склада отделения для постовой медсестры в Inpatient Medication Entry"""
    if doc.warehouse:
        doc.update_stock = 1
        return

    department = None

    # 1. Пытаемся определить отделение по палате/койке (Healthcare Service Unit)
    if doc.service_unit:
        department = frappe.db.get_value("Healthcare Service Unit", doc.service_unit, "department")

    # 2. Если койка не указана, берем отделение из активной госпитализации пациента
    if not department and doc.patient:
        inpatient_record = frappe.db.get_value("Patient", doc.patient, "inpatient_record")
        if inpatient_record:
            department = frappe.db.get_value("Inpatient Record", inpatient_record, "medical_department")

    if department:
        wh = frappe.db.get_value("Medical Department", department, "department_warehouse")
        if wh:
            doc.warehouse = wh
            doc.update_stock = 1

def create_icu_stock_issue(doc, method=None):
    """Автосписание медикаментов по таблице ICU Medication Order со склада ОРИТ"""
    # Находим таблицу, ссылающуюся на ICU Medication Order в родительском документе ОРИТ
    med_rows = []
    for df in doc.meta.get_table_fields():
        if df.options == "ICU Medication Order":
            med_rows = doc.get(df.fieldname) or []
            break

    if not med_rows:
        return

    department = doc.get("medical_department") or doc.get("department")
    if not department and doc.get("patient"):
        ir = frappe.db.get_value("Patient", doc.patient, "inpatient_record")
        if ir:
            department = frappe.db.get_value("Inpatient Record", ir, "medical_department")

    warehouse = frappe.db.get_value("Medical Department", department, "department_warehouse") if department else None
    if not warehouse:
        frappe.log_error(f"Не настроен склад для отделения {department}", "ICU Stock Issue")
        return

    items_to_issue = []
    for row in med_rows:
        if not row.medication or not row.total_qty or row.total_qty <= 0:
            continue
        # В справочнике Medication Marley привязан складской Item (поле item)
        item_code = frappe.db.get_value("Medication", row.medication, "item")
        if item_code:
            items_to_issue.append({
                "item_code": item_code,
                "qty": row.total_qty,
                "s_warehouse": warehouse,
                "cost_center": frappe.get_cached_value("Company", doc.get("company") or frappe.defaults.get_defaults().company, "cost_center")
            })

    if not items_to_issue:
        return

    se = frappe.get_doc({
        "doctype": "Stock Entry",
        "stock_entry_type": "Material Issue",
        "posting_date": frappe.utils.today(),
        "items": items_to_issue,
        "remarks": f"Автосписание ОРИТ по документу {doc.doctype} {doc.name} (Пациент: {doc.get('patient')})"
    })
    se.insert(ignore_permissions=True)
    se.submit()
