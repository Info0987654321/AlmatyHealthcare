# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import json
import re
import frappe
import requests
from almatyhealthcare.api.ai_assistant import scrub_pii, get_fast_models


def tg_request(method: str, payload: dict):
    token = frappe.conf.get("tg_patient_bot_token")
    if not token:
        return None
    tg_host = "api." + "telegram.org"
    url = f"https://{tg_host}/bot{token}/{method}"
    try:
        return requests.post(url, json=payload, timeout=15).json()
    except Exception as e:
        frappe.log_error(str(e), "Telegram Bot Request Error")
        return None


def get_main_keyboard():
    return {
        "keyboard": [
            [{"text": "📅 Записаться на прием"}, {"text": "👨‍⚕️ Наши врачи"}],
            [{"text": "👩‍💼 Связаться с регистратурой"}],
        ],
        "resize_keyboard": True,
    }


def get_clinic_public_context() -> str:
    try:
        practitioners = frappe.get_all(
            "Healthcare Practitioner",
            filters={"status": "Active"},
            fields=["practitioner_name", "department"],
            limit=30,
        )
        if not practitioners:
            return ""
        lines = [
            f"- {p.practitioner_name}" + (f" ({p.department})" if p.department else "")
            for p in practitioners
        ]
        return "\nСписок действующих врачей клиники:\n" + "\n".join(lines)
    except Exception:
        return ""


def ask_patient_gemini(user_text: str) -> str:
    api_key = frappe.conf.get("gemini_api_key")
    if not api_key:
        return "ИИ-консультант временно недоступен. Нажмите «Связаться с регистратурой»."

    safe_text = scrub_pii(user_text)[:1000]
    clinic_info = get_clinic_public_context()

    system_prompt = f"""Ты — вежливый виртуальный администратор клиники Almaty Healthcare (г. Алматы).
ПРАВИЛА:
1. НИКОГДА не ставь диагнозы и не назначай лечение или лекарства. При жалобах рекомендуй очный прием врача.
2. При острой боли, высокой температуре или угрозе жизни сразу советуй вызвать скорую помощь (103) или нажать «Связаться с регистратурой».
3. Используй только реальный список врачей ниже. Не выдумывай цены, если их нет в списке.
4. Если пациент хочет записаться на прием, предложи ему нажать кнопку «📅 Записаться на прием» внизу экрана или оставить свой номер телефона и желаемого врача — регистратура свяжется с ним для подтверждения времени.
{clinic_info}
Отвечай кратко, дружелюбно, на языке обращения пациента (русский или казахский)."""

    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"parts": [{"text": safe_text}]}],
        "generationConfig": {"maxOutputTokens": 1024, "temperature": 0.4},
    }

    google_host = "generativelanguage." + "googleapis.com"
    base_url = f"https://{google_host}/v1beta"
    for model in get_fast_models(base_url, headers):
        try:
            resp = requests.post(
                f"{base_url}/models/{model}:generateContent",
                headers=headers,
                json=payload,
                timeout=30,
            )
            if resp.status_code == 200:
                candidates = resp.json().get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "")
        except Exception:
            continue
    return "Сейчас я не могу обработать запрос автоматически. Нажмите «👩‍💼 Связаться с регистратурой», и администратор вам поможет."


@frappe.whitelist(allow_guest=True)
def webhook():
    try:
        update = json.loads(frappe.request.data or "{}")
    except Exception:
        return "ok"

    callback = update.get("callback_query")
    if callback:
        cb_id = callback.get("id")
        chat_id = callback.get("message", {}).get("chat", {}).get("id")
        data = callback.get("data")
        tg_request("answerCallbackQuery", {"callback_query_id": cb_id})

        if data == "accept_pd" and chat_id:
            frappe.cache().set_value(f"tg_pd_consent:{chat_id}", "1")
            tg_request(
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": "Спасибо! Согласие принято.\n\nЯ виртуальный администратор **Almaty Healthcare**. Задайте свой вопрос или выберите действие в меню ниже:",
                    "parse_mode": "Markdown",
                    "reply_markup": get_main_keyboard(),
                },
            )
        return "ok"

    message = update.get("message")
    if not message or not message.get("text"):
        return "ok"

    chat = message.get("chat", {})
    chat_id = chat.get("id")
    text = message.get("text", "").strip()
    user_info = message.get("from", {})
    full_name = f"{user_info.get('first_name', '')} {user_info.get('last_name', '')}".strip()
    username = f"@{user_info['username']}" if user_info.get("username") else "без username"
    registry_id = frappe.conf.get("tg_registry_chat_id")

    if registry_id and str(chat_id) == str(registry_id):
        reply_to = message.get("reply_to_message", {})
        reply_text = reply_to.get("text", "")
        match = re.search(r"ID:\s*(-?\d+)", reply_text)
        if match:
            target_chat_id = int(match.group(1))
            if text.lower() == "/bot":
                frappe.cache().delete_value(f"tg_human_mode:{target_chat_id}")
                tg_request("sendMessage", {"chat_id": registry_id, "text": f"✅ Диалог с пациентом (ID: {target_chat_id}) возвращен ИИ-боту."})
                tg_request("sendMessage", {"chat_id": target_chat_id, "text": "Администратор завершил диалог. Если у вас остались вопросы, я снова на связи!"})
            else:
                tg_request("sendMessage", {"chat_id": target_chat_id, "text": f"👩‍💼 **Регистратура:**\n{text}", "parse_mode": "Markdown"})
        return "ok"

    has_consent = frappe.cache().get_value(f"tg_pd_consent:{chat_id}")
    if text == "/start" or not has_consent:
        tg_request(
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": (
                    "Здравствуйте! Вас приветствует клиника **Almaty Healthcare**.\n\n"
                    "В соответствии с Законом РК «О персональных данных и их защите», для записи на прием и консультации подтвердите согласие на сбор и обработку ваших персональных данных."
                ),
                "parse_mode": "Markdown",
                "reply_markup": {
                    "inline_keyboard": [
                        [{"text": "✅ Согласен на обработку данных", "callback_data": "accept_pd"}]
                    ]
                },
            },
        )
        return "ok"

    if text == "👩‍💼 Связаться с регистратурой":
        frappe.cache().set_value(f"tg_human_mode:{chat_id}", "1", expires_in_sec=7200)
        tg_request(
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": "Ваш запрос передан в регистратуру. Напишите ваш вопрос или номер телефона — администратор ответит вам прямо в этом чате.",
            },
        )
        if registry_id:
            tg_request(
                "sendMessage",
                {
                    "chat_id": registry_id,
                    "text": f"🔔 **Новый запрос в регистратуру**\nПациент: {full_name} ({username})\nID: {chat_id}\n\n_Ответьте (Reply) на это сообщение, чтобы написать пациенту. Команда /bot вернет диалог ИИ._",
                    "parse_mode": "Markdown",
                },
            )
        return "ok"

    if frappe.cache().get_value(f"tg_human_mode:{chat_id}"):
        if registry_id:
            tg_request(
                "sendMessage",
                {
                    "chat_id": registry_id,
                    "text": f"💬 Сообщение от {full_name} (ID: {chat_id}):\n{text}",
                },
            )
        return "ok"

    if text == "📅 Записаться на прием":
        tg_request(
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": "Напишите в одном сообщении:\n1. **К какому врачу** хотите попасть\n2. **Желаемую дату и время**\n3. **Ваше ФИО и номер телефона**\n\nМы сразу передадим заявку в регистратуру для бронирования времени!",
                "parse_mode": "Markdown",
            },
        )
        frappe.cache().set_value(f"tg_booking_step:{chat_id}", "1", expires_in_sec=600)
        return "ok"

    if frappe.cache().get_value(f"tg_booking_step:{chat_id}"):
        frappe.cache().delete_value(f"tg_booking_step:{chat_id}")
        frappe.cache().set_value(f"tg_human_mode:{chat_id}", "1", expires_in_sec=7200)
        tg_request(
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": "✅ Спасибо! Ваша заявка на запись передана в регистратуру. Администратор проверит расписание и подтвердит время в этом чате.",
                "reply_markup": get_main_keyboard(),
            },
        )
        if registry_id:
            tg_request(
                "sendMessage",
                {
                    "chat_id": registry_id,
                    "text": f"📅 **Заявка на запись к врачу**\nОт: {full_name} ({username})\nID: {chat_id}\n\nДанные пациента:\n{text}\n\n_Ответьте (Reply) на это сообщение, чтобы подтвердить запись._",
                    "parse_mode": "Markdown",
                },
            )
        return "ok"

    reply = ask_patient_gemini(text)
    tg_request(
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": reply,
            "reply_markup": get_main_keyboard(),
        },
    )
    return "ok"
