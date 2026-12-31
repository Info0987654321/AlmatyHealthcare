# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

from almatyhealthcare.api.mz_connector import setup_mz_connector_fields
from almatyhealthcare.api.eds import setup_eds_fields
import os
import zipfile
import xml.etree.ElementTree as ET
import openpyxl
import frappe

def load_all():
    app_path = frappe.get_app_path("almatyhealthcare")
    seed_dir = os.path.join(app_path, "seed_data")

    import_icd10(os.path.join(seed_dir, "Code Value.xlsx"))
    import_medications(os.path.join(seed_dir, "reestr_2026-11-05.xlsx"))
    create_role_profiles()
    setup_mz_connector_fields() 
    
    from almatyhealthcare.surgery_forms import setup_all as setup_surgery
    from almatyhealthcare.permissions_fix import apply as fix_perms, setup_staff_profiles
    setup_surgery()
    fix_perms()
    setup_staff_profiles()

    frappe.db.commit()
    print("=== Импорт справочников успешно завершен! ===")

def import_icd10(filepath):
    if not os.path.exists(filepath):
        print("Файл Code Value.xlsx не найден")
        return

    if not frappe.db.exists("Code System", "МКБ-10"):
        frappe.get_doc({
            "doctype": "Code System",
            "code_system": "МКБ-10",
            "uri": "http://hl7.org",
            "description": "Международная классификация болезней 10-го пересмотра"
        }).insert(ignore_permissions=True)
        frappe.db.commit()

    wb = openpyxl.load_workbook(filepath, read_only=True)
    ws = wb.active
    rows = ws.iter_rows(min_row=2, values_only=True)

    count = 0
    for row in rows:
        if not row or len(row) < 2 or not row[1]:
            continue
        code_system = str(row[0] or "МКБ-10").strip()
        code_value = str(row[1]).strip()
        display = str((row[2] if len(row) > 2 else "") or code_value).strip()[:140]

        if not frappe.db.exists("Code Value", {"code_system": code_system, "code_value": code_value}):
            doc = frappe.get_doc({
                "doctype": "Code Value",
                "code_system": code_system,
                "code_value": code_value,
                "display": display
            })
            doc.insert(ignore_permissions=True)
            count += 1
            if count % 500 == 0:
                frappe.db.commit()
                print(f"Загружено МКБ-10: {count}...")

    print(f"Итого добавлено кодов МКБ-10: {count}")

def ensure_medication_defaults():
    med_class = "ГРЛС РК"
    if not frappe.db.exists("Medication Class", med_class):
        frappe.get_doc({"doctype": "Medication Class", "medication_class": med_class}).insert(ignore_permissions=True)

    uom = "Unit"
    if not frappe.db.exists("UOM", uom):
        frappe.get_doc({"doctype": "UOM", "uom_name": uom}).insert(ignore_permissions=True)

    dosage_form = "Стандартная"
    if not frappe.db.exists("Dosage Form", dosage_form):
        frappe.get_doc({"doctype": "Dosage Form", "dosage_form": dosage_form}).insert(ignore_permissions=True)

    frappe.db.commit()
    return med_class, uom, dosage_form

def import_medications(filepath):
    if not os.path.exists(filepath):
        print("Файл реестра ЛС не найден")
        return

    if not frappe.db.exists("DocType", "Medication"):
        print("DocType Medication не найден, пропускаем импорт ЛС")
        return

    med_class, uom, dosage_form = ensure_medication_defaults()

    with zipfile.ZipFile(filepath) as z:
        root = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))

    rows = root.findall(".//{*}row")
    count = 0
    seen = set()

    for row in rows[1:]:
        vals = ["".join(c.itertext()).strip() for c in row.findall("{*}c")]
        if len(vals) < 3 or not vals[2]:
            continue

        reg_num = vals[1][:140] if len(vals) > 1 else ""
        trade_name = vals[2][:140]
        inn = vals[7][:140] if len(vals) > 7 and vals[7] else trade_name

        if trade_name in seen:
            continue
        seen.add(trade_name)

        if not frappe.db.exists("Medication", {"generic_name": trade_name}):
            try:
                doc = frappe.get_doc({
                    "doctype": "Medication",
                    "generic_name": trade_name,
                    "medication_class": med_class,
                    "strength": 1,
                    "strength_uom": uom,
                    "dosage_form": dosage_form,
                    "national_drug_code": reg_num,
                    "abbr": inn[:10]
                })
                doc.insert(ignore_permissions=True)
                count += 1
                if count % 500 == 0:
                    frappe.db.commit()
                    print(f"Загружено препаратов из ГРЛС: {count}...")
            except Exception as e:
                if count == 0:
                    print("Ошибка на первой записи:", e)

    print(f"Итого добавлено препаратов в справочник: {count}")

def create_role_profiles():
    profiles = {
        "Клиника: Главврач / Администратор": [
            "Healthcare Administrator",
            "Accounts Manager",
            "Stock Manager",
            "HR Manager",
            "Report Manager",
        ],
        "Клиника: Врач": [
            "Healthcare Practitioner",
            "Physician",
        ],
        "Клиника: Регистратор (Ресепшен)": [
            "Healthcare User",
            "Accounts User",
        ],
        "Клиника: Медсестра / Лаборант": [
            "Nursing User",
            "Laboratory User",
        ],
    }

    created = 0
    for profile_name, roles in profiles.items():
        if frappe.db.exists("Role Profile", profile_name):
            continue
        valid_roles = [{"role": r} for r in roles if frappe.db.exists("Role", r)]
        if valid_roles:
            doc = frappe.get_doc({
                "doctype": "Role Profile",
                "role_profile": profile_name,
                "roles": valid_roles,
            })
            doc.insert(ignore_permissions=True)
            created += 1

    frappe.db.commit()
    print(f"Создано профилей ролей: {created}")
