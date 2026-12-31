# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe
from frappe.permissions import add_permission, update_permission_property

def run():
    # 1. Создаем недостающие узкие роли (если каких-то еще нет)
    narrow_roles = [
        "ICU Doctor",
        "ICU Nurse",
        "Surgeon",
        "OT Nurse",         # Операционная медсестра
        "Ward Physician",   # Лечащий врач отделения
        "Ward Nurse",       # Постовая медсестра отделения
        "Emergency Doctor",
        "Emergency Nurse",
        "Receptionist"      # Регистратор приемного покоя
    ]
    
    for role_name in narrow_roles:
        if not frappe.db.exists("Role", role_name):
            doc = frappe.get_doc({
                "doctype": "Role",
                "role_name": role_name,
                "desk_access": 1
            })
            doc.insert(ignore_permissions=True)
            print(f"Создана роль: {role_name}")

    # 2. Забираем критические права у общих ролей (Physician и Nursing User)
    # Удаляем прямой доступ общей роли Physician к реанимации и наркозным картам
    frappe.db.delete("Custom DocPerm", {"role": "Physician", "parent": ["in", ["ICU Intensive Care Sheet", "Anesthesia Record"]]})
    
    # Удаляем у общей роли Nursing User доступ к ОРИТ, операциям и врачебным назначениям
    frappe.db.delete("Custom DocPerm", {"role": "Nursing User", "parent": [
        "in", ["ICU Intensive Care Sheet", "Anesthesia Record", "Clinical Procedure", "Operation Protocol", "Inpatient Medication Order"]
    ]})

    # Урезаем опасные права у Nursing User на общие справочники (оставляем только Read)
    for dt in ["Healthcare Practitioner", "Patient", "Intake Output Type", "Code System", "Code Value", "Patient Insurance Policy"]:
        if frappe.db.exists("Custom DocPerm", {"role": "Nursing User", "parent": dt}):
            for perm in ["write", "create", "delete", "submit", "cancel", "import"]:
                update_permission_property(dt, "Nursing User", 0, perm, 0)

    # 3. Настраиваем права для узких ролей ОРИТ
    # ICU Doctor: полный доступ к листу ОРИТ и наркозной карте (без Delete)
    for dt in ["ICU Intensive Care Sheet", "Anesthesia Record"]:
        add_permission(dt, "ICU Doctor", 0)
        for perm in ["read", "write", "create", "submit", "amend", "print", "export"]:
            update_permission_property(dt, "ICU Doctor", 0, perm, 1)
        for perm in ["delete", "cancel"]:
            update_permission_property(dt, "ICU Doctor", 0, perm, 0)

    # ICU Nurse: редактирование и дополнение (без Create, Submit, Delete, Cancel)
    for dt in ["ICU Intensive Care Sheet", "Anesthesia Record"]:
        add_permission(dt, "ICU Nurse", 0)
        for perm in ["read", "write", "amend", "print"]:
            update_permission_property(dt, "ICU Nurse", 0, perm, 1)
        for perm in ["create", "submit", "delete", "cancel"]:
            update_permission_property(dt, "ICU Nurse", 0, perm, 0)

    # Surgeon: только чтение ОРИТ и наркозной карты, полный доступ к операциям
    for dt in ["ICU Intensive Care Sheet", "Anesthesia Record"]:
        add_permission(dt, "Surgeon", 0)
        update_permission_property(dt, "Surgeon", 0, "read", 1)
        update_permission_property(dt, "Surgeon", 0, "print", 1)
        for perm in ["write", "create", "submit", "delete", "cancel"]:
            update_permission_property(dt, "Surgeon", 0, perm, 0)

    for dt in ["Clinical Procedure", "Operation Protocol"]:
        if frappe.db.exists("DocType", dt):
            add_permission(dt, "Surgeon", 0)
            for perm in ["read", "write", "create", "submit", "amend", "print"]:
                update_permission_property(dt, "Surgeon", 0, perm, 1)

    # 4. Запрещаем физическое удаление карт для всех медицинских ролей
    med_roles = narrow_roles + ["Physician", "Nursing User"]
    med_doctypes = ["Patient", "Inpatient Record", "ICU Intensive Care Sheet", "Anesthesia Record", "Clinical Note", "Nursing Task", "Intake Output Entry"]
    for role in med_roles:
        for dt in med_doctypes:
            if frappe.db.exists("Custom DocPerm", {"role": role, "parent": dt}):
                update_permission_property(dt, role, 0, "delete", 0)

    frappe.db.commit()
    frappe.clear_cache()
    print("Готово! Роли и права успешно обновлены.")
