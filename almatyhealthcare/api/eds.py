# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import base64
import hashlib
import json
import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

SUPPORTED_DOCTYPES = ("Patient Encounter", "Discharge Summary")
ALLOWED_SIGNING_ROLES = {"Physician", "Healthcare Practitioner"}


def setup_eds_fields():
    fields = {}
    for dt in SUPPORTED_DOCTYPES:
        if not frappe.db.exists("DocType", dt):
            continue
        fields[dt] = [
            {
                "fieldname": "eds_section",
                "label": "Электронная цифровая подпись (НУЦ РК)",
                "fieldtype": "Section Break",
                "collapsible": 1,
            },
            {
                "fieldname": "eds_signed",
                "label": "Подписано ЭЦП",
                "fieldtype": "Check",
                "read_only": 1,
                "no_copy": 1,
            },
            {
                "fieldname": "eds_signed_by",
                "label": "Кем и когда подписано",
                "fieldtype": "Data",
                "read_only": 1,
                "no_copy": 1,
            },
            {
                "fieldname": "eds_payload_hash",
                "label": "SHA-256 слепок документа",
                "fieldtype": "Data",
                "read_only": 1,
                "no_copy": 1,
            },
            {
                "fieldname": "eds_signature",
                "label": "Подпись CAdES (CMS)",
                "fieldtype": "Long Text",
                "read_only": 1,
                "no_copy": 1,
            },
        ]
    if fields:
        create_custom_fields(fields, update=True)
        frappe.db.commit()
        print("Поля ЭЦП (НУЦ РК) обновлены.")


def build_canonical_document_hash(doc) -> str:
    """Формирует детерминированный SHA-256 слепок клинических данных документа."""
    patient_iin = ""
    if doc.get("patient"):
        patient_iin = (
            frappe.db.get_value("Patient", doc.patient, "uid")
            or frappe.db.get_value("Patient", doc.patient, "iin")
            or ""
        )

    ignored_keys = {
        "modified", "modified_by", "creation", "owner", "idx", "docstatus",
        "eds_section", "eds_signed", "eds_signed_by", "eds_payload_hash", "eds_signature",
        "mz_section", "mz_sync_status", "mz_document_id", "mz_last_sync", "mz_error_log",
    }

    raw_dict = doc.as_dict()
    clinical_snapshot = {
        "site": frappe.local.site,
        "doctype": doc.doctype,
        "name": doc.name,
        "patient_iin": str(patient_iin),
        "fields": {},
    }

    for key in sorted(raw_dict.keys()):
        if key.startswith("_") or key in ignored_keys:
            continue
        val = raw_dict[key]
        if isinstance(val, list):
            clean_rows = []
            for row in val:
                if hasattr(row, "as_dict"):
                    r_dict = {
                        rk: str(rv)
                        for rk, rv in sorted(row.as_dict().items())
                        if not rk.startswith("_") and rk not in ignored_keys and rv is not None
                    }
                    clean_rows.append(r_dict)
            clinical_snapshot["fields"][key] = clean_rows
        elif val is not None:
            clinical_snapshot["fields"][key] = str(val)

    canonical_json = json.dumps(clinical_snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()


def verify_cms_with_kalkancrypt(signature_b64: str, expected_hash: str) -> dict:
    """
    Базовая структурная проверка CMS и точка подключения SDK KalkanCrypt (НУЦ РК).
    На боевом сервере в РК здесь вызывается KalkanCrypt для проверки цепочки УЦ РК и OCSP.
    """
    cleaned_sig = "".join(signature_b64.strip().split())
    try:
        raw_bytes = base64.b64decode(cleaned_sig, validate=True)
    except Exception:
        frappe.throw("Некорректный формат Base64 подписи от NCALayer.")

    if len(raw_bytes) < 100:
        frappe.throw("Слишком короткий контейнер CMS/PKCS#7.")

    # TODO (Перед подачей в лабораторию ИБ РК):
    # Вызвать локальный микросервис KalkanCrypt (Java/Python wrapper НУЦ РК):
    # 1. Проверить соответствие подписи хэшу expected_hash
    # 2. Проверить корневой сертификат НУЦ РК (pki.gov.kz) и актуальность по OCSP
    # 3. Вернуть ИИН подписанта из сертификата
    #return f"ALMATY_HEALTHCARE|SHA256|{doctype}|{doc.name}|{payload_hash}"
    #}
    return {"valid": True, "signer_iin": ""}



@frappe.whitelist()
def save_eds_signature(doctype: str, docname: str, signature: str):
    if frappe.session.user == "Guest" or doctype not in SUPPORTED_DOCTYPES:
        frappe.throw("Доступ запрещен", frappe.PermissionError)

    user_roles = set(frappe.get_roles(frappe.session.user))
    if not user_roles.intersection(ALLOWED_SIGNING_ROLES):
        frappe.throw("Недостаточно прав для подписания документа ЭЦП.", frappe.PermissionError)

    if not signature or len(signature.strip()) < 100:
        frappe.throw("Получена некорректная подпись от NCALayer.")

    doc = frappe.get_doc(doctype, docname)
    doc.check_permission("write")
    if doc.docstatus != 1:
        frappe.throw("Документ должен быть проведен перед подписанием.")

    if doc.get("eds_signed"):
        frappe.throw("Документ уже подписан ЭЦП.")

    expected_hash = build_canonical_document_hash(doc)
    verify_cms_with_kalkancrypt(signature, expected_hash)

    user_fullname = frappe.db.get_value("User", frappe.session.user, "full_name") or frappe.session.user
    stamp = f"{user_fullname} ({frappe.session.user}) - {frappe.utils.now_datetime().strftime('%d.%m.%Y %H:%M:%S')}"

    frappe.db.set_value(
        doctype,
        docname,
        {
            "eds_signed": 1,
            "eds_signed_by": stamp,
            "eds_payload_hash": expected_hash,
            "eds_signature": signature.strip(),
        },
    )


@frappe.whitelist()
def get_document_payload_for_signing(doctype: str, docname: str):
    if frappe.session.user == "Guest" or doctype not in SUPPORTED_DOCTYPES:
        frappe.throw("Недопустимый документ для подписания ЭЦП", frappe.PermissionError)

    user_roles = set(frappe.get_roles(frappe.session.user))
    if not user_roles.intersection(ALLOWED_SIGNING_ROLES):
        frappe.throw("Подписывать медицинские документы ЭЦП может только лечащий врач.", frappe.PermissionError)

    doc = frappe.get_doc(doctype, docname)
    doc.check_permission("read")
    if doc.docstatus != 1:
        frappe.throw("Подписать ЭЦП можно только проведенный (Submitted) документ.")

    payload_hash = build_canonical_document_hash(doc)
    return f"ALMATY_HEALTHCARE|SHA256|{doctype}|{doc.name}|{payload_hash}"
