# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe
from frappe import _

def safe_fields(doctype: str, candidates: list) -> list:
    return [f for f in candidates if frappe.db.has_column(doctype, f)]

@frappe.whitelist()
def get_patient_360_data(patient: str):
    if not patient or not frappe.db.exists("Patient", patient):
        frappe.throw(_("Пациент не найден"), frappe.DoesNotExistError)

    doc = frappe.get_doc("Patient", patient)
    doc.check_permission("read")

    allergies = doc.get("allergies") or ""

    # 1. Витальные показатели
    vitals = frappe.get_all(
        "Vital Signs",
        filters={"patient": patient, "docstatus": ["!=", 2]},
        fields=safe_fields("Vital Signs", [
            "name", "signs_date", "signs_time",
            "bp_systolic", "bp_diastolic", "bp", "pulse",
            "temperature", "respiratory_rate", "spo2", "oxygen_saturation", "bmi"
        ]),
        order_by="signs_date desc, signs_time desc",
        limit=1
    )

    # 2. Текущая госпитализация + палата/койка
    inpatient_list = frappe.get_all(
        "Inpatient Record",
        filters={"patient": patient, "status": ["not in", ["Discharged", "Cancelled"]]},
        fields=safe_fields("Inpatient Record", ["name", "status", "admitted_datetime"]),
        order_by="creation desc",
        limit=1
    )
    inpatient_data = None
    if inpatient_list:
        inpatient_data = dict(inpatient_list[0])
        inp_doc = frappe.get_doc("Inpatient Record", inpatient_data["name"])
        for occ in reversed(inp_doc.get("inpatient_occupancy") or []):
            if not occ.left:
                inpatient_data["service_unit"] = occ.service_unit
                break

    # 3. Амбулаторные приемы, диагнозы и назначения
    encounters = frappe.get_all(
        "Patient Encounter",
        filters={"patient": patient, "docstatus": 1},
        fields=safe_fields("Patient Encounter", ["name", "encounter_date", "practitioner_name", "chief_complaint"]),
        order_by="encounter_date desc",
        limit=10
    )

    diagnoses = []
    medications = []
    enc_diag_map = {}

    for enc in encounters[:5]:
        enc_doc = frappe.get_doc("Patient Encounter", enc.name)
        current_diags = []
        for d in (enc_doc.get("diagnosis") or []):
            if d.diagnosis:
                current_diags.append(d.diagnosis)
                if d.diagnosis not in diagnoses:
                    diagnoses.append(d.diagnosis)
        enc_diag_map[enc.name] = ", ".join(current_diags)

        for m in (enc_doc.get("drug_prescription") or []):
            medications.append({
                "drug": m.drug_name or m.drug_code,
                "dosage": m.dosage or "",
                "period": m.period or "",
                "date": str(enc.encounter_date),
                "source": "Амбул."
            })

    # 4. Стационарные назначения (Inpatient Medication Order)
    if frappe.db.exists("DocType", "Inpatient Medication Order"):
        imo_list = frappe.get_all(
            "Inpatient Medication Order",
            filters={"patient": patient, "docstatus": 1},
            fields=safe_fields("Inpatient Medication Order", ["name", "start_date", "creation"]),
            order_by="creation desc",
            limit=5
        )
        for imo in imo_list:
            imo_doc = frappe.get_doc("Inpatient Medication Order", imo.name)
            imo_date = str(imo.get("start_date") or imo.get("creation"))[:10]
            for entry in (imo_doc.get("medication_orders") or []):
                medications.append({
                    "drug": entry.drug_name or entry.drug,
                    "dosage": entry.dosage or "",
                    "period": entry.period or "",
                    "date": imo_date,
                    "source": "Стац."
                })

    # 5. Лабораторные анализы
    lab_tests = frappe.get_all(
        "Lab Test",
        filters={"patient": patient, "docstatus": ["!=", 2]},
        fields=safe_fields("Lab Test", ["name", "template", "status", "result_date", "creation"]),
        order_by="creation desc",
        limit=10
    )

    # 6. Хронологическая лента
    timeline = []
    for e in encounters:
        details = enc_diag_map.get(e.name) or e.get("chief_complaint") or "Осмотр проведен"
        timeline.append({
            "date": str(e.encounter_date),
            "type": "Прием врача",
            "badge": "blue",
            "title": f"Осмотр: {e.get('practitioner_name') or 'Врач'}",
            "details": details,
            "doctype": "Patient Encounter",
            "name": e.name
        })

    for l in lab_tests:
        l_date = str(l.get("result_date") or l.get("creation"))[:10]
        timeline.append({
            "date": l_date,
            "type": "Лаборатория",
            "badge": "green" if l.get("status") == "Completed" else "orange",
            "title": f"{l.get('template')} ({l.get('status')})",
            "details": "",
            "doctype": "Lab Test",
            "name": l.name
        })

    timeline.sort(key=lambda x: x["date"], reverse=True)

    return {
        "allergies": allergies,
        "vitals": vitals[0] if vitals else None,
        "inpatient": inpatient_data,
        "diagnoses": diagnoses,
        "medications": medications[:10],
        "timeline": timeline[:15]
    }
