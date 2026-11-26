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
    print("Готово: права и профиль модулей врача созданы!")

