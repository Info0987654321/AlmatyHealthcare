# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import re
import time
import frappe
import requests

ALLOWED_MEDICATION_ROLES = {
    "System Manager",
    "Healthcare Administrator",
    "Physician",
    "Nursing User",
}

IIN_PATTERN = re.compile(r"\b\d{12}\b")
PHONE_PATTERN = re.compile(
    r"(?<!\d)(\+7|8|7)[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}(?!\d)"
)
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")


def scrub_pii(text: str) -> str:
    """Маскирует персональные данные (ИИН, телефоны, email) в произвольном тексте."""
    if not text or not isinstance(text, str):
        return ""
    cleaned = IIN_PATTERN.sub("[ИИН_СКРЫТ]", text)
    cleaned = PHONE_PATTERN.sub("[ТЕЛ_СКРЫТ]", cleaned)
    cleaned = EMAIL_PATTERN.sub("[EMAIL_СКРЫТ]", cleaned)
    return cleaned


def check_rate_limit(action: str, limit: int = 15, window_sec: int = 60):
    """Ограничивает количество запросов от одного пользователя через Redis."""
    user = frappe.session.user
    cache_key = f"ai_rate_limit:{action}:{user}"
    current = frappe.cache().get_value(cache_key) or 0
    if int(current) >= limit:
        frappe.throw(
            "Превышен лимит запросов к ИИ-помощнику. Повторите попытку через минуту.",
            frappe.TooManyRequestsError,
        )
    frappe.cache().set_value(cache_key, int(current) + 1, expires_in_sec=window_sec)


def get_system_navigation_map() -> str:
    try:
        workspaces = frappe.get_all("Workspace", filters={"public": 1}, pluck="title")
        custom_doctypes = frappe.get_all(
            "DocType",
            filters={"module": ["in", ["Healthcare", "Almaty Healthcare"]]},
            pluck="name",
        )
        ws_str = ", ".join(workspaces) if workspaces else "Healthcare, Inpatient"
        dt_str = (
            ", ".join(custom_doctypes[:60])
            if custom_doctypes
            else "Patient, Patient Encounter, Inpatient Record, Lab Test"
        )
        return (
            f"\nДоступные рабочие столы (Workspace) в системе: {ws_str}."
            f"\nОсновные документы (DocType) в базе: {dt_str}."
        )
    except Exception:
        return ""


def get_safe_document_context(doctype: str, docname: str) -> str:
    """Читает открытый документ при наличии прав и полностью обезличивает ПДн."""
    if not doctype or not docname:
        return ""

    allowed_doctypes = {
        "Patient Encounter",
        "Inpatient Record",
        "Lab Test",
        "Vital Signs",
        "Clinical Note",
        "Discharge Summary",
    }
    if doctype not in allowed_doctypes:
        return ""

    try:
        doc = frappe.get_doc(doctype, docname)
        doc.check_permission("read")
    except frappe.PermissionError:
        return "\n[Системное примечание: у текущего сотрудника нет прав на просмотр этого документа.]"
    except Exception:
        return ""

    pii_fields = {
        "name", "title", "naming_series", "patient", "patient_name",
        "first_name", "last_name", "middle_name", "mobile", "phone",
        "email", "uid", "iin", "custom_iin", "address", "practitioner",
        "practitioner_name", "company", "owner", "modified_by",
    }

    clean_fields = {}
    for key, val in doc.as_dict().items():
        if key.startswith("_") or key in pii_fields or not val:
            continue
        if isinstance(val, str):
            clean_fields[key] = scrub_pii(val)[:1500]
        elif isinstance(val, (int, float)):
            clean_fields[key] = val

    if not clean_fields:
        return ""
    return f"\nОбезличенные клинические данные текущего документа ({doctype}): {clean_fields}"


def get_reference_context(prompt: str) -> str:
    """Ищет точные коды МКБ-10 и препараты из ГРЛС РК в базе клиники."""
    if not prompt:
        return ""

    stop_words = {
        "код", "мкб", "мкб10", "препарат", "лекарство", "реестр",
        "какой", "найти", "подскажи", "есть", "для", "при", "добавить",
    }
    words = [
        w for w in re.findall(r"[а-яА-ЯёЁa-zA-Z0-9.-]{3,}", prompt)
        if w.lower() not in stop_words
    ]
    if not words:
        return ""

    context_parts = []
    icd_matches = []
    med_matches = []

    for word in [w.capitalize() for w in words[:4]] + words[:4]:
        if len(icd_matches) < 8:
            rows = frappe.get_all(
                "Code Value",
                filters={"code_system": "МКБ-10"},
                or_filters=[
                    ["code_value", "like", f"%{word}%"],
                    ["display", "like", f"%{word}%"],
                ],
                fields=["code_value", "display"],
                limit=5,
            )
            for r in rows:
                entry = f"{r.code_value} - {r.display}"
                if entry not in icd_matches:
                    icd_matches.append(entry)

        if len(med_matches) < 8 and frappe.db.exists("DocType", "Medication"):
            meds = frappe.get_all(
                "Medication",
                or_filters=[
                    ["generic_name", "like", f"%{word}%"],
                    ["national_drug_code", "like", f"%{word}%"],
                    ["abbr", "like", f"%{word}%"],
                ],
                fields=["generic_name", "national_drug_code", "medication_class"],
                limit=5,
            )
            for m in meds:
                reg = f" (Рег. № {m.national_drug_code})" if m.national_drug_code else ""
                status = f" [{m.medication_class}]" if m.medication_class else ""
                entry = f"{m.generic_name}{reg}{status}"
                if entry not in med_matches:
                    med_matches.append(entry)

    if icd_matches:
        context_parts.append("\nНайденные записи в базе клиники (МКБ-10):\n- " + "\n- ".join(icd_matches[:8]))
    if med_matches:
        context_parts.append("\nНайденные препараты в базе клиники:\n- " + "\n- ".join(med_matches[:8]))

    return "\n".join(context_parts)


def get_fast_models(base_url: str, headers: dict) -> list:
    cached = frappe.cache().get_value("almaty_gemini_fast_models")
    if cached:
        return cached

    models = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3-flash"]
    skip_words = ("tts", "audio", "image", "embedding", "aqa", "robotics", "pro", "ultra")
    try:
        m_resp = requests.get(f"{base_url}/models", headers=headers, timeout=10)
        if m_resp.status_code == 200:
            available = [
                m["name"].replace("models/", "")
                for m in m_resp.json().get("models", [])
                if "generateContent" in m.get("supportedGenerationMethods", [])
                and not any(w in m["name"].lower() for w in skip_words)
            ]
            if available:
                available.sort(key=lambda x: (0 if ("lite" in x or "flash" in x or "argon" in x) else 1, x))
                models = available[:4]
                frappe.cache().set_value("almaty_gemini_fast_models", models, expires_in_sec=3600)
    except Exception:
        pass
    return models
@frappe.whitelist()
def add_custom_medication(medication_name: str, inn: str = ""):
    """Добавляет новый препарат в справочник клиники со статусом проверки администратором."""
    if frappe.session.user == "Guest":
        frappe.throw("Доступ запрещен", frappe.PermissionError)

    user_roles = set(frappe.get_roles(frappe.session.user))
    if not user_roles.intersection(ALLOWED_MEDICATION_ROLES):
        frappe.throw("Недостаточно прав для добавления препаратов в справочник.", frappe.PermissionError)

    check_rate_limit("add_med", limit=10, window_sec=60)

    clean_name = scrub_pii((medication_name or "").strip())[:140]
    if not clean_name:
        frappe.throw("Укажите название препарата")

    existing = frappe.db.get_value("Medication", {"generic_name": clean_name}, "name")
    if existing:
        return {
            "status": "exists",
            "name": existing,
            "message": f"Препарат «{clean_name}» уже есть в справочнике.",
        }

    med_class = "Добавлено врачом (на проверке)"
    if not frappe.db.exists("Medication Class", med_class):
        frappe.get_doc({"doctype": "Medication Class", "medication_class": med_class}).insert(ignore_permissions=True)

    uom = "Unit"
    if not frappe.db.exists("UOM", uom):
        frappe.get_doc({"doctype": "UOM", "uom_name": uom}).insert(ignore_permissions=True)

    dosage_form = "Стандартная"
    if not frappe.db.exists("Dosage Form", dosage_form):
        frappe.get_doc({"doctype": "Dosage Form", "dosage_form": dosage_form}).insert(ignore_permissions=True)

    doc = frappe.get_doc(
        {
            "doctype": "Medication",
            "generic_name": clean_name,
            "medication_class": med_class,
            "strength": 1,
            "strength_uom": uom,
            "dosage_form": dosage_form,
            "abbr": scrub_pii((inn or clean_name).strip())[:10],
        }
    )
    doc.insert(ignore_permissions=True)
    return {
        "status": "created",
        "name": doc.name,
        "message": f"Препарат «{clean_name}» добавлен в справочник с пометкой «{med_class}».",
    }


@frappe.whitelist()
def ask_gemini(prompt: str, doctype: str = None, docname: str = None):
    if frappe.session.user == "Guest":
        frappe.throw("Доступ запрещен", frappe.PermissionError)

    check_rate_limit("ask_gemini", limit=15, window_sec=60)

    raw_prompt = (prompt or "").strip()[:2000]
    if not raw_prompt:
        frappe.throw("Введите вопрос для ИИ-помощника.")

    safe_prompt = scrub_pii(raw_prompt)

    api_key = frappe.conf.get("gemini_api_key")
    if not api_key:
        frappe.throw("API ключ Gemini не настроен в конфигурации сервера.")

    nav_context = get_system_navigation_map()
    doc_context = get_safe_document_context(doctype, docname)
    ref_context = get_reference_context(safe_prompt)

    system_instruction = f"""Ты — встроенный ИИ-инструктор и ассистент медицинской информационной системы Almaty Healthcare (на базе Frappe v16 и Marley Healthcare).

СТРОГИЕ ПРАВИЛА ОТВЕТОВ:
1. НИКОГДА не выдумывай названия кнопок, вкладок и разделов. Используй ТОЛЬКО реальные названия документов Frappe / Marley Healthcare.
2. Поиск в системе всегда выполняется через верхнюю строку глобального поиска (Awesomebar, клавиши Ctrl+K или Ctrl+G) или через левое меню рабочих столов (Workspace).
3. Если переданы обезличенные клинические данные текущего документа, помогай врачу с анализом, сводкой или черновиком выписки (подчеркивая, что окончательное решение принимает лечащий врач).
4. СПРАВОЧНИКИ МКБ-10 И ЛЕКАРСТВ РК (ГИБРИДНЫЙ РЕЖИМ):
   - Если в блоке «Найденные записи в базе клиники» есть совпадения по МКБ-10 или препаратам, опирайся в ПЕРВУЮ ОЧЕРЕДЬ на них, указывая точный код МКБ-10 или регистрационный номер РК.
   - Если препарата или кода МКБ нет в найденных записях базы клиники: прямо предупреди врача фразой «В загруженном Госреестре ЛС РК (ГРЛС) / справочнике МКБ-10 клиники точного совпадения не найдено...».
   - Если врач искал лекарство и его не оказалось в базе, в самом конце ответа добавь специальный тег на новой строке: [ADD_MED:Точное название препарата|МНН], чтобы в интерфейсе чата появилась кнопка быстрого добавления.

РЕАЛЬНАЯ КАРТА ИНТЕРФЕЙСА ALMATY HEALTHCARE:
- **Регистрация и карта пациента**: левое меню -> раздел Healthcare -> **Patient** -> кнопка **+ Add Patient** (вверху справа) -> заполнить ФИО, пол, дату рождения, ИИН/телефон -> нажать **Save**.
- **Запись на прием**: **Patient Appointment** -> **+ Add Patient Appointment** -> выбрать пациента (**Patient**), врача (**Healthcare Practitioner**), дату и время -> **Save**.
- **Прием врача (осмотр)**: **Patient Encounter** -> **+ Add Patient Encounter** -> выбрать пациента и врача -> заполнить жалобы (**Symptoms**) и диагноз (**Diagnosis**) -> нажать **Save** и **Submit**.
- **Назначение анализов**:
  - Из приема врача: **Patient Encounter** -> таблица **Investigations** (или **Lab Tests**) -> добавить **Lab Test Template** -> при **Submit** создадутся заявки в лабораторию.
  - Напрямую: **Lab Test** -> **+ Add Lab Test** -> выбрать шаблон (**Lab Test Template**) и пациента -> **Save** и **Submit**.
- **Назначение лекарств**: внутри **Patient Encounter** -> таблица **Drug Prescription** -> выбрать препарат, дозировку (**Dosage**) и длительность (**Period**) -> **Save** и **Submit**.
- **Стационар**:
  - Левое меню -> **Almaty Inpatient** -> **Inpatient Record** (список госпитализированных).
  - Заселение в палату: открыть **Inpatient Record** (Admission Scheduled) -> кнопка **Admit** -> выбрать палату/койку (**Service Unit**).
  - Назначения в стационаре: **Medication Order** / **Medication Entry**, показатели — **Vital Signs**, уход — **Nursing Task**, дневники — **Clinical Note**.
  - Выписка: в **Inpatient Record** нажать **Discharge**, эпикриз — **Discharge Summary**.
- **Оплата и счета**: **Billing & Payments** -> **Sales Invoice** и **Payment Entry**.
{nav_context}{doc_context}{ref_context}

Отвечай четко, по шагам и лаконично, выделяя названия разделов и кнопок жирным шрифтом. Язык ответа — язык вопроса пользователя."""

    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"parts": [{"text": safe_prompt}]}],
        "generationConfig": {"maxOutputTokens": 4096, "temperature": 0.3},
    }

    host = "generativelanguage." + "googleapis.com"
    base_url = f"https://{host}/v1beta"
    models = get_fast_models(base_url, headers)

    last_error = ""
    for model in models:
        url = f"{base_url}/models/{model}:generateContent"
        for attempt in range(2):
            try:
                response = requests.post(url, headers=headers, json=payload, timeout=60)
                if response.status_code == 200:
                    data = response.json()
                    first_candidate = next(iter(data.get("candidates", [])), {})
                    parts = first_candidate.get("content", {}).get("parts", [])
                    first_part = next(iter(parts), {})
                    return first_part.get("text", "Пустой ответ от модели.")
                last_error = f"Model {model}: HTTP {response.status_code}"
                if response.status_code == 503:
                    time.sleep(1.5)
                    continue
                break
            except requests.exceptions.RequestException:
                last_error = f"Model {model}: сетевой таймаут или ошибка соединения"
                break

    frappe.log_error(last_error, "Gemini API Error")
    frappe.throw("Сервер ИИ временно перегружен и не успел ответить. Попробуйте повторить запрос через несколько секунд.")

