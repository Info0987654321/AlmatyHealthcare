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
