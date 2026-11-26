import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

SUPPORTED_DOCTYPES = ("Patient Encounter", "Discharge Summary")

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
    print("Поля ЭЦП (НУЦ РК) настроены.")

@frappe.whitelist()
def get_document_payload_for_signing(doctype, docname):
    if frappe.session.user == "Guest" or doctype not in SUPPORTED_DOCTYPES:
        frappe.throw("Недопустимый документ для подписания ЭЦП")

    doc = frappe.get_doc(doctype, docname)
    doc.check_permission("read")
    if doc.docstatus != 1:
        frappe.throw("Подписать ЭЦП можно только проведенный (Submitted) документ")

    return f"ALMATY_HEALTHCARE|{frappe.local.site}|{doctype}|{doc.name}|{doc.modified}|{frappe.session.user}"

@frappe.whitelist()
def save_eds_signature(doctype, docname, signature):
    if frappe.session.user == "Guest" or doctype not in SUPPORTED_DOCTYPES:
        frappe.throw("Доступ запрещен")

    if not signature or len(signature) < 50:
        frappe.throw("Получена некорректная подпись от NCALayer")

    doc = frappe.get_doc(doctype, docname)
    doc.check_permission("write")
    if doc.docstatus != 1:
        frappe.throw("Документ должен быть проведен перед подписанием")

    if doc.get("eds_signed"):
        frappe.throw("Документ уже подписан ЭЦП")

    user_fullname = frappe.db.get_value("User", frappe.session.user, "full_name") or frappe.session.user
    stamp = f"{user_fullname} ({frappe.session.user}) — {frappe.utils.now_datetime().strftime('%d.%m.%Y %H:%M:%S')}"

    frappe.db.set_value(doctype, docname, {
        "eds_signed": 1,
        "eds_signed_by": stamp,
        "eds_signature": signature,
    })
    frappe.db.commit()
    return {"status": "ok", "signed_by": stamp}

