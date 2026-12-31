# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe

@frappe.whitelist()
def get_anesthesia_matrix(record_name: str):
    doc = frappe.get_doc("Anesthesia Record", record_name)
    patient_name = frappe.db.get_value("Patient", doc.patient, "patient_name") or doc.patient
    rows = []
    for item in doc.monitoring_table:
        tp = str(item.time_point or "").replace(",", ":").replace(".", ":").strip()
        sbp, dbp = None, None
        if item.bp and "/" in str(item.bp):
            parts = str(item.bp).split("/")
            sbp = int(parts[0]) if parts[0].isdigit() else None
            dbp = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
        rows.append({
            "time_point": tp,
            "HR": item.pulse,
            "SBP": sbp,
            "DBP": dbp,
            "SPO2": item.spo2,
            "DRUGS": item.drugs_given
        })
    return {
        "patient_name": patient_name,
        "date": str(doc.anesthesia_date or ""),
        "anesthesia_type": doc.anesthesia_type or "",
        "asa_class": doc.asa_class or "",
        "rows": rows
    }

@frappe.whitelist()
def upsert_anesthesia_cell(record_name: str, time_str: str, parameter_code: str, value: str):
    doc = frappe.get_doc("Anesthesia Record", record_name)
    doc.flags.ignore_validate_update_after_submit = True
    target_row = None
    for item in doc.monitoring_table:
        if str(item.time_point or "").replace(",", ":").replace(".", ":").strip() == time_str:
            target_row = item
            break

    if not target_row:
        target_row = doc.append("monitoring_table", {"time_point": time_str})

    if parameter_code == "HR":
        target_row.pulse = int(float(value)) if value not in (None, "") else None
    elif parameter_code == "SPO2":
        target_row.spo2 = int(float(value)) if value not in (None, "") else None
    elif parameter_code == "DRUGS":
        target_row.drugs_given = str(value) if value not in (None, "") else ""
    elif parameter_code in ("SBP", "DBP"):
        cur_sbp, cur_dbp = "", ""
        if target_row.bp and "/" in str(target_row.bp):
            parts = str(target_row.bp).split("/")
            cur_sbp = parts[0]
            cur_dbp = parts[1] if len(parts) > 1 else ""
        if parameter_code == "SBP":
            cur_sbp = str(value or "")
        else:
            cur_dbp = str(value or "")
        target_row.bp = f"{cur_sbp}/{cur_dbp}" if (cur_sbp or cur_dbp) else ""

    doc.save(ignore_permissions=True)
    return {"status": "ok"}

@frappe.whitelist()
def get_anesthesia_list():
    records = frappe.get_all(
        "Anesthesia Record",
        filters={"docstatus": ["<", 2]},
        fields=["name", "patient", "anesthesia_date", "anesthesia_type", "asa_class", "anesthesiologist"],
        order_by="anesthesia_date desc, modified desc",
        limit=50
    )
    for r in records:
        r["patient_name"] = frappe.db.get_value("Patient", r.patient, "patient_name") or r.patient
    return records
