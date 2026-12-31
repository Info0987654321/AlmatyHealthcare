# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe


@frappe.whitelist()
def switch_language(lang):
  if frappe.session.user == "Guest":
    frappe.throw("Доступ запрещен")
  if lang not in ("ru", "kk", "en"):
    frappe.throw("Неподдерживаемый язык")

  frappe.db.set_value("User", frappe.session.user, "language", lang)
  frappe.db.commit()
  frappe.clear_cache(user=frappe.session.user)
  return lang
