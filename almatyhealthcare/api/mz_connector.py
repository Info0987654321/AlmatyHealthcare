# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import json
import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from almatyhealthcare.api.eds import build_canonical_document_hash, SUPPORTED_DOCTYPES

MZ_DOCTYPES = ("Patient Encounter", "Discharge Summary", "Lab Test")


def setup_mz_connector_fields():
    fields = {}
    for dt in MZ_DOCTYPES:
        if not frappe.db.exists("DocType", dt):
            continue
        fields[dt] = [
            {
                "fieldname": "mz_section",
                "label": "Интеграция с МЗ РК (ЭПЗ / Smart Bridge)",
                "fieldtype": "Section Break",
                "collapsible": 1,
            },
            {
                "fieldname": "mz_sync_status",
                "label": "Статус передачи в МЗ РК",
                "fieldtype": "Select",
                "options": "Не отправлено\nВ очереди\nВ процессе отправки\nОтправлено в МЗ РК\nОшибка выгрузки",
                "default": "Не отправлено",
                "read_only": 1,
                "no_copy": 1,
            },
            {
                "fieldname": "mz_document_id",
                "label": "ID документа в ЭПЗ МЗ РК",
                "fieldtype": "Data",
                "read_only": 1,
                "no_copy": 1,
            },
            {
                "fieldname": "mz_last_sync",
                "label": "Время последней синхронизации",
                "fieldtype": "Datetime",
                "read_only": 1,
                "no_copy": 1,
            },
            {
                "fieldname": "mz_error_log",
                "label": "Ответ / Ошибка шлюза МЗ РК",
                "fieldtype": "Small Text",
                "read_only": 1,
                "no_copy": 1,
            },
        ]
    if fields:
        create_custom_fields(fields, update=True)
        frappe.db.commit()
        print("Поля коннектора МЗ РК обновлены.")


def validate_document_integrity(doc):
    """Проверяет наличие ЭЦП и целостность SHA-256 слепка перед отправкой в МЗ РК."""
    if doc.doctype in SUPPORTED_DOCTYPES:
        if not doc.get("eds_signed") or not doc.get("eds_signature"):
            frappe.throw("Документ не подписан ЭЦП врача. Передача в контур МЗ РК запрещена.")

        stored_hash = doc.get("eds_payload_hash")
        if stored_hash:
            current_hash = build_canonical_document_hash(doc)
            if current_hash != stored_hash:
                frappe.throw("Нарушена целостность документа: данные изменились после подписания ЭЦП.")


def build_emr_payload(doctype: str, docname: str) -> dict:
    """Формирует структурированный пакет Электронной медицинской записи (ЭМЗ) по стандартам РК."""
    doc = frappe.get_doc(doctype, docname)
    validate_document_integrity(doc)

    patient = frappe.get_doc("Patient", doc.patient) if doc.get("patient") else None

    payload = {
        "system": "AlmatyHealthcare",
        "site": frappe.local.site,
        "doctype": doctype,
        "document_id": doc.name,
        "document_date": str(doc.get("encounter_date") or doc.get("creation")),
        "patient": {
            "iin": (patient.get("uid") or patient.get("iin")) if patient else "",
            "full_name": patient.get("patient_name") if patient else "",
            "sex": patient.get("sex") if patient else "",
            "dob": str(patient.get("dob")) if (patient and patient.get("dob")) else "",
        },
        "practitioner": doc.get("practitioner_name") or doc.get("owner"),
        "eds_signed": bool(doc.get("eds_signed")),
        "eds_payload_hash": doc.get("eds_payload_hash") or "",
        "eds_signature": doc.get("eds_signature") or "",
    }
    return payload


@frappe.whitelist()
def queue_document_for_mz(doctype: str, docname: str):
    """Ставит подписанный и проведенный документ в очередь на отправку в контур МЗ РК."""
    if frappe.session.user == "Guest" or doctype not in MZ_DOCTYPES:
        frappe.throw("Недопустимый тип документа", frappe.PermissionError)

    doc = frappe.get_doc(doctype, docname)
    doc.check_permission("write")
    if doc.docstatus != 1:
        frappe.throw("В МЗ РК можно передавать только проведенные (Submitted) документы.")

    validate_document_integrity(doc)

    frappe.db.set_value(
        doctype,
        docname,
        {
            "mz_sync_status": "В очереди",
            "mz_last_sync": frappe.utils.now_datetime(),
            "mz_error_log": "Ожидает отправки в шлюз Smart Bridge (mz_gateway_url в site_config.json)",
        },
    )
    return {"status": "queued"}


def process_mz_sync_queue():
    """Фоновая задача планировщика (запускается по расписанию)."""
    gateway_url = frappe.conf.get("mz_gateway_url")
    if not gateway_url:
        return

    for dt in MZ_DOCTYPES:
        if not frappe.db.exists("DocType", dt):
            continue
        pending = frappe.get_all(
            dt,
            filters={"docstatus": 1, "mz_sync_status": "В очереди"},
            pluck="name",
            limit=50,
        )
        for name in pending:
            try:
                frappe.db.set_value(dt, name, "mz_sync_status", "В процессе отправки")
                frappe.db.commit()

                payload = build_emr_payload(dt, name)
                # Точка интеграции с SOAP/REST адаптером ВШЭП (Smart Bridge)
                frappe.db.set_value(
                    dt,
                    name,
                    {
                        "mz_sync_status": "В очереди",
                        "mz_last_sync": frappe.utils.now_datetime(),
                        "mz_error_log": f"Пакет сформирован ({len(json.dumps(payload))} байт), готов к отправке на {gateway_url}",
                    },
                )
            except Exception as e:
                frappe.db.set_value(
                    dt,
                    name,
                    {
                        "mz_sync_status": "Ошибка выгрузки",
                        "mz_last_sync": frappe.utils.now_datetime(),
                        "mz_error_log": str(e)[:250],
                    },
                )
            frappe.db.commit()

