# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

def create_doctype_if_missing(name, module, autoname, fields, istable=0):
    if frappe.db.exists("DocType", name):
        return
    perms = []
    if not istable:
        for role in ["System Manager", "Healthcare Administrator", "Healthcare Practitioner", "Physician", "Nursing User"]:
            if frappe.db.exists("Role", role):
                perms.append({
                    "role": role,
                    "read": 1,
                    "write": 1,
                    "create": 1,
                    "submit": 0 if role == "Nursing User" else 1,
                    "cancel": 1 if role in ("System Manager", "Healthcare Administrator") else 0,
                })
    frappe.get_doc({
        "doctype": "DocType",
        "name": name,
        "module": module,
        "custom": 1,
        "istable": istable,
        "is_submittable": 0 if istable else 1,
        "autoname": autoname,
        "fields": fields,
        "permissions": perms,
    }).insert(ignore_permissions=True)

def setup_icu():
    module = "Almaty Inpatient" if frappe.db.exists("Module Def", "Almaty Inpatient") else "Healthcare"

    create_doctype_if_missing("ICU Hourly Monitoring Item", module, "hash", [
        {"fieldname": "hour_time", "label": "Time (Hour)", "fieldtype": "Data", "in_list_view": 1, "reqd": 1},
        {"fieldname": "bp", "label": "BP (mmHg)", "fieldtype": "Data", "in_list_view": 1},
        {"fieldname": "pulse", "label": "Heart Rate", "fieldtype": "Int", "in_list_view": 1},
        {"fieldname": "spo2", "label": "SpO2 (%)", "fieldtype": "Int", "in_list_view": 1},
        {"fieldname": "temp_c", "label": "T° тела", "fieldtype": "Float", "in_list_view": 1},
        {"fieldname": "ventilation_mode", "label": "ИВЛ / О2 (режим, FiO2)", "fieldtype": "Data", "in_list_view": 1},
        {"fieldname": "infusion_ml", "label": "Infused (ml)", "fieldtype": "Int", "in_list_view": 1},
        {"fieldname": "diuresis_ml", "label": "Diuresis (ml)", "fieldtype": "Int", "in_list_view": 1},
        {"fieldname": "notes", "label": "Medications / Notes", "fieldtype": "Data", "in_list_view": 1},
    ], istable=1)
    create_doctype_if_missing("ICU Intensive Care Sheet", module, "ICU-.YYYY.-.#####", [
        {"fieldname": "patient", "label": "Patient", "fieldtype": "Link", "options": "Patient", "reqd": 1, "in_list_view": 1},
        {"fieldname": "inpatient_record", "label": "Inpatient Record", "fieldtype": "Link", "options": "Inpatient Record"},
        {"fieldname": "service_unit", "label": "ICU Bed", "fieldtype": "Link", "options": "Healthcare Service Unit"},
        {"fieldname": "sheet_date", "label": "Observation Date (Day)", "fieldtype": "Date", "reqd": 1, "in_list_view": 1},
        {"fieldname": "col_1", "fieldtype": "Column Break"},
        {"fieldname": "intensivist", "label": "Intensivist", "fieldtype": "Link", "options": "Healthcare Practitioner", "reqd": 1, "in_list_view": 1},
        {"fieldname": "icu_nurse", "label": "ICU Nurse", "fieldtype": "Data"},
        {"fieldname": "gcs_score", "label": "Glasgow Coma Scale (GCS, score)", "fieldtype": "Int"},
        {"fieldname": "respiratory_support", "label": "Respiratory Support", "fieldtype": "Select", "options": "Spontaneous Breathing\nИнсуффляция О2 (маска/канюли)\nNIV (CPAP / BiPAP)\nMechanical Ventilation (intubation / tracheostomy)"},
        {"fieldname": "sec_doctor", "label": "Intensivist Progress Note and Orders", "fieldtype": "Section Break"},
        {"fieldname": "doctor_summary", "label": "Progress Note and Orders", "fieldtype": "Text Editor", "reqd": 1},
        {"fieldname": "sec_hourly", "label": "Hourly Monitoring (ICU)", "fieldtype": "Section Break"},
        {"fieldname": "hourly_monitoring", "label": "Hourly Observation Chart", "fieldtype": "Table", "options": "ICU Hourly Monitoring Item"},
        {"fieldname": "sec_balance", "label": "24-Hour Fluid Balance", "fieldtype": "Section Break"},
        {"fieldname": "total_in_ml", "label": "Total Fluid Intake in 24h (ml)", "fieldtype": "Int", "read_only": 1},
        {"fieldname": "col_bal_1", "fieldtype": "Column Break"},
        {"fieldname": "total_out_ml", "label": "Total Fluid Output / Diuresis (ml)", "fieldtype": "Int", "read_only": 1},
        {"fieldname": "col_bal_2", "fieldtype": "Column Break"},
        {"fieldname": "water_balance_ml", "label": "Fluid Balance (ml)", "fieldtype": "Int", "read_only": 1},
    ])

    create_custom_fields({
        "ICU Intensive Care Sheet": [
            {"fieldname": "eds_section", "label": "Electronic Digital Signature (NCA RK)", "fieldtype": "Section Break", "hidden": 1},
            {"fieldname": "eds_signed", "label": "Signed with EDS", "fieldtype": "Check", "read_only": 1, "no_copy": 1, "hidden": 1},
            {"fieldname": "eds_signed_by", "label": "Signed By and Timestamp", "fieldtype": "Data", "read_only": 1, "no_copy": 1, "hidden": 1},
            {"fieldname": "eds_signature", "label": "CAdES (CMS) Signature", "fieldtype": "Long Text", "read_only": 1, "no_copy": 1, "hidden": 1},
        ]
    }, update=True)


    frappe.db.commit()
    print("Лист интенсивной терапии ОРИТ успешно создан!")
