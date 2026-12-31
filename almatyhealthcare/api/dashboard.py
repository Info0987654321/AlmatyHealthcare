# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe

@frappe.whitelist()
def get_icu_beds_status():
    # Берем все активные листы ОРИТ (docstatus < 2)
    sheets = frappe.get_all(
        "ICU Intensive Care Sheet",
        filters={"docstatus": ["<", 2]},
        fields=[
            "name", "patient", "service_unit", "sheet_date",
            "respiratory_support", "gcs_score", "water_balance_ml"
        ],
        order_by="sheet_date desc, modified desc"
    )

    # Группируем по койке (берем самый свежий лист для каждой койки)
    active_by_bed = {}
    for s in sheets:
        if s.service_unit and s.service_unit not in active_by_bed:
            active_by_bed[s.service_unit] = s

    # Берем все койки (Healthcare Service Unit), где разрешено размещение пациентов
    beds = frappe.get_all(
        "Healthcare Service Unit",
        filters={"allow_appointments": 0, "is_group": 0},
        fields=["name", "healthcare_service_unit_name", "occupancy_status"],
        order_by="name asc"
    )

    result = []
    for bed in beds:
        sheet = active_by_bed.get(bed.name)
        bed_info = {
            "name": bed.name,
            "bed_number": bed.healthcare_service_unit_name or bed.name,
            "status": "Occupied" if sheet else "Available",
            "current_patient": sheet.patient if sheet else None,
            "current_flowsheet": sheet.name if sheet else None,
            "is_ventilated": bool(sheet and sheet.respiratory_support and "Ventilation" in sheet.respiratory_support),
            "vitals": {},
            "has_alarm": False
        }

        if sheet:
            patient_name = frappe.db.get_value("Patient", sheet.patient, "patient_name")
            bed_info["patient_name"] = patient_name or sheet.patient

            # Берем последнюю заполненную строку из почасового мониторинга
            last_rows = frappe.get_all(
                "ICU Hourly Monitoring Item",
                filters={"parent": sheet.name, "parenttype": "ICU Intensive Care Sheet"},
                fields=["hour_time", "bp", "pulse", "spo2", "temp_c"],
                order_by="idx desc",
                limit=1
            )
            if last_rows:
                row = last_rows[0]
                sbp, dbp = None, None
                if row.bp and "/" in str(row.bp):
                    parts = str(row.bp).split("/")
                    sbp = int(parts[0]) if parts[0].isdigit() else None
                    dbp = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None

                vitals = {
                    "HR": row.pulse,
                    "SBP": sbp,
                    "DBP": dbp,
                    "SPO2": row.spo2,
                    "TEMP": row.temp_c
                }
                bed_info["vitals"] = vitals

                if (vitals.get("SPO2") and vitals["SPO2"] < 90) or \
                   (vitals.get("HR") and (vitals["HR"] > 125 or vitals["HR"] < 45)) or \
                   (vitals.get("SBP") and (vitals["SBP"] < 85 or vitals["SBP"] > 180)):
                    bed_info["has_alarm"] = True

        result.append(bed_info)
    return result
