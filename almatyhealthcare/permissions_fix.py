# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe

def apply():
    for role in ["Healthcare Practitioner", "Physician", "Healthcare User"]:
        if frappe.db.exists("Role", role) and not frappe.db.exists("Custom DocPerm", {"parent": "Company", "role": role}):
            frappe.get_doc({
                "doctype": "Custom DocPerm",
                "parent": "Company",
                "parenttype": "DocType",
                "parentfield": "permissions",
                "role": role,
                "read": 1,
                "select": 1,
            }).insert(ignore_permissions=True)

    if frappe.db.exists("Role Profile", "Клиника: Врач"):
        rp = frappe.get_doc("Role Profile", "Клиника: Врач")
        existing = {r.role for r in rp.roles}
        for r in ["Healthcare User", "Nursing User"]:
            if r not in existing and frappe.db.exists("Role", r):
                rp.append("roles", {"role": r})
        rp.save(ignore_permissions=True)

    mp_name = "Модули: Только медицина (Врач)"
    allowed = {
        "Almaty Healthcare", "Almaty Inpatient", "Almaty Diagnostics",
        "Almaty Outpatient", "Almaty Emergency", "Almaty Surgery",
        "Almaty Rehabilitation", "Almaty Insurance", "Healthcare", "Contacts"
    }
    if not frappe.db.exists("Module Profile", mp_name):
        all_mods = frappe.get_all("Module Def", pluck="name")
        blocked = [{"module": m} for m in all_mods if m not in allowed]
        frappe.get_doc({
            "doctype": "Module Profile",
            "module_profile_name": mp_name,
            "block_modules": blocked,
        }).insert(ignore_permissions=True)

    frappe.db.commit()
    print("Права врача и профиль медицинских модулей настроены!")

def setup_staff_profiles():
    staff_roles = {
        "Клиника: Регистратор (Ресепшен)": ["Healthcare User", "Accounts User"],
        "Клиника: Медсестра": ["Nursing User", "Healthcare User"],
        "Клиника: Лаборант": ["Laboratory User", "Healthcare User"],
    }

    for profile_name, roles in staff_roles.items():
        if not frappe.db.exists("Role Profile", profile_name):
            valid_roles = [{"role": r} for r in roles if frappe.db.exists("Role", r)]
            if valid_roles:
                frappe.get_doc({
                    "doctype": "Role Profile",
                    "role_profile": profile_name,
                    "roles": valid_roles,
                }).insert(ignore_permissions=True)

    module_profiles = {
        "Модули: Регистратура (Ресепшен)": {
            "Almaty Healthcare", "Almaty Outpatient", "Healthcare", "Accounts", "Contacts"
        },
        "Модули: Медсестра": {
            "Almaty Healthcare", "Almaty Inpatient", "Almaty Outpatient",
            "Almaty Emergency", "Almaty Surgery", "Healthcare", "Contacts"
        },
        "Модули: Лаборант": {
            "Almaty Healthcare", "Almaty Diagnostics", "Healthcare", "Contacts"
        },
    }

    all_mods = frappe.get_all("Module Def", pluck="name")
    for mp_name, allowed in module_profiles.items():
        if not frappe.db.exists("Module Profile", mp_name):
            blocked = [{"module": m} for m in all_mods if m not in allowed]
            frappe.get_doc({
                "doctype": "Module Profile",
                "module_profile_name": mp_name,
                "block_modules": blocked,
            }).insert(ignore_permissions=True)

    frappe.db.commit()
    print("Профили для Регистратуры, Медсестер и Лаборантов созданы!")

def fix_service_unit_permissions():
    doctypes = ["Company", "Healthcare Service Unit Type", "Healthcare Service Unit", "Medical Department"]
    roles = ["Healthcare Practitioner", "Physician", "Healthcare User", "Nursing User", "Laboratory User"]
    for dt in doctypes:
        if not frappe.db.exists("DocType", dt):
            continue
        for role in roles:
            if frappe.db.exists("Role", role) and not frappe.db.exists("Custom DocPerm", {"parent": dt, "role": role}):
                frappe.get_doc({
                    "doctype": "Custom DocPerm",
                    "parent": dt,
                    "parenttype": "DocType",
                    "parentfield": "permissions",
                    "role": role,
                    "read": 1,
                    "select": 1,
                }).insert(ignore_permissions=True)
    frappe.db.commit()
    print("Права на чтение отделений и типов коек для персонала настроены!")

def harden_medical_permissions():
    restricted_roles = ["Physician", "Healthcare Practitioner", "Nursing User", "Laboratory User", "Healthcare User"]
    medical_doctypes = [
        "Patient", "Patient Encounter", "Inpatient Record",
        "Inpatient Medication Order", "Inpatient Medication Entry",
        "ICU Intensive Care Sheet", "Operation Protocol", "Anesthesia Record",
        "Pretransfusion Epicrisis", "Transfusion Protocol",
        "Clinical Procedure", "Lab Test", "Vital Signs"
    ]
    for dt in medical_doctypes:
        if not frappe.db.exists("DocType", dt):
            continue
        for role in restricted_roles:
            frappe.db.sql("""
                UPDATE `tabDocPerm`
                SET `delete` = 0, `export` = 0
                WHERE parent = %s AND role = %s
            """, (dt, role))
            frappe.db.sql("""
                UPDATE `tabCustom DocPerm`
                SET `delete` = 0, `export` = 0
                WHERE parent = %s AND role = %s
            """, (dt, role))
    frappe.db.commit()
    print("Жесткая матрица прав ИБ (запрет удаления и экспорта ПДн) применена!")
