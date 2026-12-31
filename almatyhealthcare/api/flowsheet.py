# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe

@frappe.whitelist()
def get_flowsheet_matrix(flowsheet_name: str):
    doc = frappe.get_doc("ICU Intensive Care Sheet", flowsheet_name)
    patient_name = frappe.db.get_value("Patient", doc.patient, "patient_name") or doc.patient

    rows = []
    for item in doc.hourly_monitoring:
        sbp, dbp = None, None
        if item.bp and "/" in str(item.bp):
            parts = str(item.bp).split("/")
            sbp = int(parts[0]) if parts[0].isdigit() else None
            dbp = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None

        rows.append({
            "hour_time": item.hour_time,
            "HR": item.pulse,
            "SBP": sbp,
            "DBP": dbp,
            "SPO2": item.spo2,
            "TEMP": item.temp_c,
            "VENT_MODE": item.ventilation_mode,
            "INFUSION": item.infusion_ml,
            "DIURESIS": item.diuresis_ml,
            "NOTES": item.notes
        })

    return {
        "patient": doc.patient,
        "patient_name": patient_name,
        "date": str(doc.sheet_date),
        "rows": rows
    }

@frappe.whitelist()
def upsert_cell_value(flowsheet_name: str, hour_str: str, parameter_code: str, value: str):
    doc = frappe.get_doc("ICU Intensive Care Sheet", flowsheet_name)

    # Ищем строку на этот час в таблице hourly_monitoring
    target_row = None
    for item in doc.hourly_monitoring:
        if item.hour_time == hour_str:
            target_row = item
            break

    if not target_row:
        target_row = doc.append("hourly_monitoring", {"hour_time": hour_str})

    # Маппинг колонок Vue -> поля вашей таблицы ICU Hourly Monitoring Item
    if parameter_code == "HR":
        target_row.pulse = int(float(value)) if value not in (None, "") else None
    elif parameter_code == "SPO2":
        target_row.spo2 = int(float(value)) if value not in (None, "") else None
    elif parameter_code == "TEMP":
        target_row.temp_c = float(str(value).replace(",", ".")) if value not in (None, "") else None
    elif parameter_code == "VENT_MODE":
        target_row.ventilation_mode = str(value) if value not in (None, "") else ""
    elif parameter_code == "INFUSION":
        target_row.infusion_ml = int(float(value)) if value not in (None, "") else 0
    elif parameter_code == "DIURESIS":
        target_row.diuresis_ml = int(float(value)) if value not in (None, "") else 0
    elif parameter_code == "NOTES":
        target_row.notes = str(value) if value not in (None, "") else ""
    elif parameter_code in ("SBP", "DBP"):
        # Собираем АД в формат "120/80" для поля bp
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

    # Автоматический пересчет гидробаланса в шапке листа
    total_in = sum((r.infusion_ml or 0) for r in doc.hourly_monitoring)
    total_out = sum((r.diuresis_ml or 0) for r in doc.hourly_monitoring)
    doc.total_in_ml = total_in
    doc.total_out_ml = total_out
    doc.water_balance_ml = total_in - total_out

    doc.save(ignore_permissions=True)

    frappe.publish_realtime(
        event="icu_cell_updated",
        message={"flowsheet": flowsheet_name, "hour": hour_str, "parameter_code": parameter_code},
        after_commit=True
    )
    return {"status": "ok", "water_balance_ml": doc.water_balance_ml}

@frappe.whitelist()
def get_medications_for_sheet(flowsheet_name: str):
    rows = frappe.get_all("ICU Medication Order", filters={"parent": flowsheet_name}, fields=["name", "medication", "dosage", "rate", "comment"], order_by="idx asc")
    meds = []
    for m in rows:
        label = f"💊 {m.medication}"
        if m.dosage:
            label += f" ({m.dosage})"
        if m.rate:
            label += f" [{m.rate}]"
        # Парсим уже проставленные часы из comment вида "08:00:+, 14:00:+"
        marks = {}
        if m.comment:
            for part in str(m.comment).split(","):
                if ":" in part and "=" in part:
                    h, val = part.strip().split("=", 1)
                    marks[h] = val
        meds.append({"row_name": m.name, "label": label, "marks": marks})
    return meds

@frappe.whitelist()
def upsert_medication_mark(row_name: str, hour_str: str, value: str):
    comment = frappe.db.get_value("ICU Medication Order", row_name, "comment") or ""
    marks = {}
    for part in str(comment).split(","):
        if "=" in part:
            h, val = part.strip().split("=", 1)
            marks[h] = val
    if value in (None, ""):
        marks.pop(hour_str, None)
    else:
        marks[hour_str] = str(value).strip()
    new_comment = ", ".join(f"{k}={v}" for k, v in sorted(marks.items()))
    frappe.db.set_value("ICU Medication Order", row_name, {
        "comment": new_comment,
        "total_qty": float(len(marks))
    })
    return {"status": "ok"}
