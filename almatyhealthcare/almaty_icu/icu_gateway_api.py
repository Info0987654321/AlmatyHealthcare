# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import today, now_datetime

ALLOWED_ICU_ROLES = {
    "System Manager",
    "Healthcare Administrator",
    "Physician",
    "Nursing User",
}

@frappe.whitelist(methods=["POST"])
def receive_icu_vitals():
    if frappe.session.user == "Guest":
        frappe.throw(_("Доступ запрещен"), frappe.PermissionError)

    user_roles = set(frappe.get_roles(frappe.session.user))
    if not user_roles.intersection(ALLOWED_ICU_ROLES):
        frappe.throw(_("Недостаточно прав для записи данных ОРИТ"), frappe.PermissionError)

    data = frappe.request.get_json() or {}
    bed_code = (data.get("bed_code") or "").strip()
    if not bed_code:
        frappe.throw(_("bed_code обязателен"))

    # 1. Находим койку ОРИТ по ID монитора
    service_unit = frappe.db.get_value("Healthcare Service Unit", {"monitor_bed_code": bed_code}, "name")
    if not service_unit:
        frappe.throw(_("Койка с кодом монитора {0} не найдена").format(bed_code), frappe.DoesNotExistError)

    # 2. Находим активного пациента на этой койке
    inpatient_record = frappe.db.get_value(
        "Inpatient Record",
        {"service_unit": service_unit, "status": "Admitted"},
        ["name", "patient"],
        as_dict=True
    )
    if not inpatient_record:
        return {"status": "ignored", "reason": f"На койке {service_unit} нет активного пациента"}

    current_date = data.get("sheet_date") or today()
    hour_label = (data.get("hour_time") or now_datetime().strftime("%H:00")).strip()

    # 3. Ищем открытый (Draft) лист интенсивной терапии за текущую дату
    sheet_name = frappe.db.get_value(
        "ICU Intensive Care Sheet",
        {
            "patient": inpatient_record.patient,
            "sheet_date": current_date,
            "docstatus": 0
        },
        "name"
    )

    if sheet_name:
        sheet = frappe.get_doc("ICU Intensive Care Sheet", sheet_name)
    else:
        sheet = frappe.get_doc({
            "doctype": "ICU Intensive Care Sheet",
            "patient": inpatient_record.patient,
            "inpatient_record": inpatient_record.name,
            "service_unit": service_unit,
            "sheet_date": current_date
        })

    # 4. Ищем строку за этот час (чтобы обновлять её, а не плодить дубли)
    target_row = None
    for row in sheet.get("hourly_monitoring") or []:
        if (row.hour_time or "").strip() == hour_label:
            target_row = row
            break

    if not target_row:
        target_row = sheet.append("hourly_monitoring", {"hour_time": hour_label})

    # Заполняем показатели только если они переданы в пакете (монитор и ИВЛ могут слать отдельно)
    if data.get("bp"):
        target_row.bp = str(data.get("bp"))[:20]
    if data.get("pulse") is not None:
        target_row.pulse = int(data.get("pulse"))
    if data.get("spo2") is not None:
        target_row.spo2 = int(data.get("spo2"))
    if data.get("temp_c") is not None:
        target_row.temp_c = float(data.get("temp_c"))
    if data.get("ventilation_mode"):
        target_row.ventilation_mode = str(data.get("ventilation_mode"))[:64]
    if data.get("notes"):
        existing = target_row.notes or ""
        new_note = str(data.get("notes"))[:100]
        if new_note not in existing:
            target_row.notes = f"{existing}; {new_note}".strip("; ")

    sheet.save(ignore_permissions=True)

    return {
        "status": "ok",
        "sheet": sheet.name,
        "patient": inpatient_record.patient,
        "hour": hour_label
    }
