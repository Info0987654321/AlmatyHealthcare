# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import json
import requests
import frappe
from frappe import _

@frappe.whitelist()
def check_interactions(patient: str, drugs: str, diagnoses: str = ""):
    if frappe.session.user == "Guest":
        frappe.throw(_("Доступ запрещен"), frappe.PermissionError)

    api_key = frappe.conf.get("gemini_api_key")
    if not api_key:
        frappe.throw(_("API-ключ Gemini не настроен"))

    drug_list = json.loads(drugs) if isinstance(drugs, str) else drugs
    if not drug_list:
        frappe.throw(_("Добавьте хотя бы один препарат"))

    allergies = "Не указаны"
    patient_info = "Не указаны"
    if patient and frappe.db.exists("Patient", patient):
        p_doc = frappe.get_doc("Patient", patient)
        p_doc.check_permission("read")
        allergies = p_doc.get("allergies") or "Не указаны"
        sex = p_doc.get("sex") or "Не указан"
        age = p_doc.get_age() if hasattr(p_doc, "get_age") else ""
        patient_info = f"Пол: {sex}, Возраст: {age}"

    prompt = (
        "Ты - клинический фармаколог. Проанализируй терапию.\n"
        f"Пациент: {patient_info}. Аллергии: {allergies}. Диагнозы: {diagnoses or 'нет'}.\n"
        f"Препараты: {', '.join(drug_list)}\n\n"
        "Ответь кратко на русском по 4 пунктам:\n"
        "1. Конфликт с аллергоанамнезом.\n"
        "2. Межлекарственные взаимодействия (риски).\n"
        "3. Дублирование действующих веществ (МНН).\n"
        "4. Рекомендации врачу."
    )

    host = "generativelanguage." + "googleapis.com"
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 4096}
    }

    last_error = ""
    for model in ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3-flash"]:
        url = f"https://{host}/v1beta/models/{model}:generateContent"
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        if resp.status_code == 200:
            data = resp.json()
            return data.get("candidates").pop(0).get("content").get("parts").pop(0).get("text")
        last_error = f"{model} ({resp.status_code}): {resp.text}"

    frappe.log_error(last_error, "Gemini Drug Interaction Error")
    frappe.throw(_("Ошибка при обращении к ИИ-сервису. Проверьте логи."))
