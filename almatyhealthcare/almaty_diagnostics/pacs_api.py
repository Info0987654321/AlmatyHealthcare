# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe
from frappe import _

OHIF_VIEWER_URL = "https://pacs.almaty.one/ohif/viewer"



ALLOWED_PACS_ROLES = {
    "System Manager",
    "Healthcare Administrator",
    "Physician",
    "Radiology User",
}

@frappe.whitelist(methods=["POST"])
def on_study_received():
    if frappe.session.user == "Guest":
        frappe.throw(_("Доступ запрещен"), frappe.PermissionError)

    user_roles = set(frappe.get_roles(frappe.session.user))
    if not user_roles.intersection(ALLOWED_PACS_ROLES):
        frappe.throw(_("Недостаточно прав для регистрации PACS исследования"), frappe.PermissionError)

    data = frappe.request.get_json() or {}
    study_uid = (data.get("study_instance_uid") or "").strip()
    accession = (data.get("accession_number") or "").strip()
    patient_id = (data.get("patient_id") or "").strip()

    if not study_uid:
        frappe.throw(_("study_instance_uid is required"))

    viewer_link = f"{OHIF_VIEWER_URL}?StudyInstanceUIDs={study_uid}"



    # Укажите ваш DocType лучевой диагностики (по умолчанию Clinical Procedure)
    target_doctype = "Clinical Procedure"
    exam_name = None

    if accession and frappe.db.has_column(target_doctype, "accession_number"):
        exam_name = frappe.db.get_value(target_doctype, {"accession_number": accession}, "name")

    if exam_name:
        frappe.db.set_value(target_doctype, exam_name, {
            "study_instance_uid": study_uid,
            "pacs_viewer_url": viewer_link
        })
        return {"status": "linked", "docname": exam_name, "viewer_url": viewer_link}

    # Если исследование пришло без совпадения по AccessionNumber — пишем в лог для сверки
    frappe.log_error(
        title=f"Unlinked PACS Study: {study_uid}",
        message=f"PatientID: {patient_id}, Accession: {accession}, Link: {viewer_link}"
    )
    return {"status": "unlinked_logged", "study_uid": study_uid, "viewer_url": viewer_link}

