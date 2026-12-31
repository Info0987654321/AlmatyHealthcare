# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import json
import frappe
from frappe import _
from frappe.utils import now_datetime

ALLOWED_LIS_ROLES = {
    "System Manager",
    "Healthcare Administrator",
    "Laboratory User",
    "Physician",
}


@frappe.whitelist(methods=["POST"])
def receive_analyzer_results(specimen_id=None, results=None, analyzer_name=None, auto_submit=0):
    if frappe.session.user == "Guest":
        frappe.throw(_("Доступ запрещен"), frappe.PermissionError)

    user_roles = set(frappe.get_roles(frappe.session.user))
    if not user_roles.intersection(ALLOWED_LIS_ROLES):
        frappe.throw(_("Недостаточно прав для загрузки результатов анализатора"), frappe.PermissionError)

    if isinstance(results, str):
        try:
            results = json.loads(results)
        except Exception:
            frappe.throw(_("Некорректный формат JSON в параметре results"))

    if not specimen_id or not isinstance(results, list) or not results:
        frappe.throw(_("specimen_id and non-empty results list are required"))

    if len(results) > 200:
        frappe.throw(_("Превышен максимальный размер пакета (не более 200 показателей)"))

    if not frappe.db.exists("Specimen", specimen_id):
        frappe.throw(_("Specimen {0} not found").format(specimen_id))

    updated = []
    unmatched = []

    for item in results:
        if not isinstance(item, dict):
            continue
        code = (str(item.get("test_code") or "")).strip()[:64]
        val = item.get("value")
        if not code or val is None:
            continue

        tpl = frappe.db.get_value("Observation Template", {"abbr": code}, "name") or frappe.db.get_value(
            "Observation Template", {"name": ["like", f"%{code}%"]}, "name"
        )
        if not tpl:
            unmatched.append({"test_code": code, "reason": "Template not found"})
            continue

        obs_name = frappe.db.get_value(
            "Observation",
            {"specimen": specimen_id, "observation_template": tpl, "docstatus": 0},
            "name",
        )
        if not obs_name:
            unmatched.append({"test_code": code, "template": tpl, "reason": "Draft Observation not found"})
            continue

        obs = frappe.get_doc("Observation", obs_name)
        obs.check_permission("write")

        if obs.permitted_data_type == "Quantity":
            try:
                obs.result_data = float(str(val).replace(",", "."))
            except (ValueError, TypeError):
                obs.result_text = str(val)[:500]
        else:
            obs.result_text = str(val)[:500]

        obs.time_of_result = now_datetime()
        if analyzer_name:
            safe_analyzer = str(analyzer_name).strip()[:100]
            obs.add_comment("Info", _("Received from analyzer: {0}").format(safe_analyzer))

        obs.save()
        if int(auto_submit or 0) == 1:
            obs.check_permission("submit")
            obs.submit()

        updated.append({"observation": obs.name, "template": tpl, "value": val})

    return {
        "status": "ok",
        "specimen_id": specimen_id,
        "updated_count": len(updated),
        "updated": updated,
        "unmatched": unmatched,
    }

