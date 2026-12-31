# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

SURGERY_DOCTYPES = (
    "Operation Protocol",
    "Anesthesia Record",
    "Pretransfusion Epicrisis",
    "Transfusion Protocol",
)

def create_doctype_if_missing(name, module, autoname, fields, istable=0):
    if frappe.db.exists("DocType", name):
        return
    perms = []
    if not istable:
        for role in ["System Manager", "Healthcare Administrator", "Healthcare Practitioner", "Physician"]:
            if frappe.db.exists("Role", role):
                perms.append({
                    "role": role,
                    "read": 1,
                    "write": 1,
                    "create": 1,
                    "submit": 1,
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

def setup_all():
    module = "Almaty Surgery" if frappe.db.exists("Module Def", "Almaty Surgery") else "Healthcare"

    create_doctype_if_missing("Anesthesia Monitoring Item", module, "hash", [
        {"fieldname": "time_point", "label": "Time", "fieldtype": "Data", "in_list_view": 1, "reqd": 1},
        {"fieldname": "bp", "label": "BP (mmHg)", "fieldtype": "Data", "in_list_view": 1},
        {"fieldname": "pulse", "label": "Heart Rate (bpm)", "fieldtype": "Int", "in_list_view": 1},
        {"fieldname": "spo2", "label": "SpO2 (%)", "fieldtype": "Int", "in_list_view": 1},
        {"fieldname": "drugs_given", "label": "Medications and Dose", "fieldtype": "Data", "in_list_view": 1},
    ], istable=1)

    create_doctype_if_missing("Operation Protocol", module, "OP-.YYYY.-.#####", [
        {"fieldname": "patient", "label": "Patient", "fieldtype": "Link", "options": "Patient", "reqd": 1, "in_list_view": 1},
        {"fieldname": "inpatient_record", "label": "Inpatient Record", "fieldtype": "Link", "options": "Inpatient Record"},
        {"fieldname": "operation_date", "label": "Start Date and Time", "fieldtype": "Datetime", "reqd": 1, "in_list_view": 1},
        {"fieldname": "end_time", "label": "End Time", "fieldtype": "Datetime"},
        {"fieldname": "col_1", "fieldtype": "Column Break"},
        {"fieldname": "surgeon", "label": "Operating Surgeon", "fieldtype": "Link", "options": "Healthcare Practitioner", "reqd": 1, "in_list_view": 1},
        {"fieldname": "assistants", "label": "Assistants", "fieldtype": "Data"},
        {"fieldname": "anesthesiologist", "label": "Anesthesiologist", "fieldtype": "Link", "options": "Healthcare Practitioner"},
        {"fieldname": "scrub_nurse", "label": "Scrub Nurse", "fieldtype": "Data"},
        {"fieldname": "sec_diag", "label": "Diagnoses and Procedure Name", "fieldtype": "Section Break"},
        {"fieldname": "preop_diagnosis", "label": "Preoperative Diagnosis (ICD-10)", "fieldtype": "Small Text", "reqd": 1},
        {"fieldname": "operation_name", "label": "Operation Name", "fieldtype": "Data", "reqd": 1},
        {"fieldname": "postop_diagnosis", "label": "Postoperative Diagnosis", "fieldtype": "Small Text", "reqd": 1},
        {"fieldname": "sec_course", "label": "Operation Course Description", "fieldtype": "Section Break"},
        {"fieldname": "operation_course", "label": "Operation Course", "fieldtype": "Text Editor", "reqd": 1},
        {"fieldname": "blood_loss_ml", "label": "Blood Loss (ml)", "fieldtype": "Int"},
        {"fieldname": "drainage", "label": "Drains and Tampons", "fieldtype": "Small Text"},
        {"fieldname": "histology", "label": "Histology Specimen", "fieldtype": "Small Text"},
    ])
    create_doctype_if_missing("Anesthesia Record", module, "AN-.YYYY.-.#####", [
        {"fieldname": "patient", "label": "Patient", "fieldtype": "Link", "options": "Patient", "reqd": 1, "in_list_view": 1},
        {"fieldname": "inpatient_record", "label": "Inpatient Record", "fieldtype": "Link", "options": "Inpatient Record"},
        {"fieldname": "anesthesia_date", "label": "Anesthesia Date", "fieldtype": "Date", "reqd": 1, "in_list_view": 1},
        {"fieldname": "col_1", "fieldtype": "Column Break"},
        {"fieldname": "anesthesiologist", "label": "Anesthesiologist-Intensivist", "fieldtype": "Link", "options": "Healthcare Practitioner", "reqd": 1, "in_list_view": 1},
        {"fieldname": "anesthetist_nurse", "label": "Nurse Anesthetist", "fieldtype": "Data"},
        {"fieldname": "asa_class", "label": "ASA Physical Status Score", "fieldtype": "Select", "options": "ASA I\nASA II\nASA III\nASA IV\nASA V\nASA E", "reqd": 1},
        {"fieldname": "anesthesia_type", "label": "Anesthesia Type", "fieldtype": "Select", "options": "General (Endotracheal)\nTotal Intravenous (TIVA)\nSpinal\nEpidural\nRegional / Nerve Block\nLocal", "reqd": 1},
        {"fieldname": "sec_prep", "label": "Premedication and Induction", "fieldtype": "Section Break"},
        {"fieldname": "premedication", "label": "Premedication", "fieldtype": "Small Text"},
        {"fieldname": "airway_management", "label": "Airway Management", "fieldtype": "Small Text"},
        {"fieldname": "sec_mon", "label": "Anesthesia Chart (Monitoring)", "fieldtype": "Section Break"},
        {"fieldname": "monitoring_table", "label": "Anesthesia Stages", "fieldtype": "Table", "options": "Anesthesia Monitoring Item"},
        {"fieldname": "sec_out", "label": "Anesthesia Course and Emergence", "fieldtype": "Section Break"},
        {"fieldname": "infusion_total", "label": "Infusion Volume / Diuresis", "fieldtype": "Small Text"},
        {"fieldname": "anesthesia_protocol", "label": "Anesthesia Protocol and Emergence", "fieldtype": "Text Editor", "reqd": 1},
    ])

    create_doctype_if_missing("Pretransfusion Epicrisis", module, "PTE-.YYYY.-.#####", [
        {"fieldname": "patient", "label": "Patient", "fieldtype": "Link", "options": "Patient", "reqd": 1, "in_list_view": 1},
        {"fieldname": "inpatient_record", "label": "Inpatient Record", "fieldtype": "Link", "options": "Inpatient Record"},
        {"fieldname": "epicrisis_date", "label": "Date and Time", "fieldtype": "Datetime", "reqd": 1, "in_list_view": 1},
        {"fieldname": "practitioner", "label": "Attending Physician", "fieldtype": "Link", "options": "Healthcare Practitioner", "reqd": 1},
        {"fieldname": "col_1", "fieldtype": "Column Break"},
        {"fieldname": "blood_group", "label": "Recipient Blood Group", "fieldtype": "Select", "options": "O (I)\nA (II)\nB (III)\nAB (IV)", "reqd": 1},
        {"fieldname": "rh_factor", "label": "Rh Factor", "fieldtype": "Select", "options": "Rh+\nRh-", "reqd": 1},
        {"fieldname": "phenotype", "label": "Phenotype / Antibodies", "fieldtype": "Data"},
        {"fieldname": "sec_ind", "label": "Transfusion Justification", "fieldtype": "Section Break"},
        {"fieldname": "lab_values", "label": "Blood Counts (Hb, Ht, Platelets)", "fieldtype": "Small Text", "reqd": 1},
        {"fieldname": "indications", "label": "Indications and Lack of Alternatives", "fieldtype": "Text Editor", "reqd": 1},
        {"fieldname": "planned_component", "label": "Blood Component and Volume (ml)", "fieldtype": "Data", "reqd": 1},
    ])

    create_doctype_if_missing("Transfusion Protocol", module, "TP-.YYYY.-.#####", [
        {"fieldname": "patient", "label": "Patient", "fieldtype": "Link", "options": "Patient", "reqd": 1, "in_list_view": 1},
        {"fieldname": "pretransfusion_epicrisis", "label": "Pretransfusion Epicrisis", "fieldtype": "Link", "options": "Pretransfusion Epicrisis"},
        {"fieldname": "transfusion_date", "label": "Transfusion Start", "fieldtype": "Datetime", "reqd": 1, "in_list_view": 1},
        {"fieldname": "practitioner", "label": "Transfusiologist", "fieldtype": "Link", "options": "Healthcare Practitioner", "reqd": 1},
        {"fieldname": "col_1", "fieldtype": "Column Break"},
        {"fieldname": "component_name", "label": "Blood Component", "fieldtype": "Data", "reqd": 1},
        {"fieldname": "container_number", "label": "Container No. / Donation Code", "fieldtype": "Data", "reqd": 1},
        {"fieldname": "blood_center", "label": "Blood Center and Expiry Date", "fieldtype": "Data", "reqd": 1},
        {"fieldname": "volume_ml", "label": "Volume (ml)", "fieldtype": "Int", "reqd": 1},
        {"fieldname": "sec_tests", "label": "Compatibility Tests", "fieldtype": "Section Break"},
        {"fieldname": "recipient_control_group", "label": "Recipient Blood Group Check", "fieldtype": "Data", "reqd": 1},
        {"fieldname": "donor_control_group", "label": "Donor Blood Group Check", "fieldtype": "Data", "reqd": 1},
        {"fieldname": "compatibility_tests", "label": "Individual Compatibility", "fieldtype": "Small Text", "reqd": 1},
        {"fieldname": "biological_test", "label": "Biological Compatibility Test", "fieldtype": "Select", "options": "Compatible (no reactions)\nIncompatible", "reqd": 1},
        {"fieldname": "sec_obs", "label": "Observation (15 / 30 / 60 min)", "fieldtype": "Section Break"},
        {"fieldname": "post_observation", "label": "Динамика АД, Heart Rate, Т° и диуреза", "fieldtype": "Text Editor", "reqd": 1},
        {"fieldname": "complications", "label": "Complications", "fieldtype": "Data", "default": "No complications observed"},
    ])

    eds_fields = {}
    for dt in SURGERY_DOCTYPES:
        eds_fields[dt] = [
            {"fieldname": "eds_section", "label": "Electronic Digital Signature (NCA RK)", "fieldtype": "Section Break", "collapsible": 1},
            {"fieldname": "eds_signed", "label": "Signed with EDS", "fieldtype": "Check", "read_only": 1, "no_copy": 1},
            {"fieldname": "eds_signed_by", "label": "Signed By and Timestamp", "fieldtype": "Data", "read_only": 1, "no_copy": 1},
            {"fieldname": "eds_signature", "label": "CAdES (CMS) Signature", "fieldtype": "Long Text", "read_only": 1, "no_copy": 1},
        ]
    create_custom_fields(eds_fields, update=True)
    frappe.db.commit()
    print("4 хирургических и трансфузиологических протокола РК созданы!")
