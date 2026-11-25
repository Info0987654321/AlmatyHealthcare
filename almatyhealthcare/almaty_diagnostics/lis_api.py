import json
import frappe
from frappe import _
from frappe.utils import now_datetime


@frappe.whitelist(methods=["POST"])
def receive_analyzer_results(specimen_id=None, results=None, analyzer_name=None, auto_submit=0):
	if isinstance(results, str):
		results = json.loads(results)

	if not specimen_id or not results:
		frappe.throw(_("specimen_id and results are required"))

	if not frappe.db.exists("Specimen", specimen_id):
		frappe.throw(_("Specimen {0} not found").format(specimen_id))

	updated = []
	unmatched = []

	for item in results:
		code = (item.get("test_code") or "").strip()
		val = item.get("value")
		if not code or val is None:
			continue

		tpl = frappe.db.get_value("Observation Template", {"abbr": code}, "name") or frappe.db.get_value(
			"Observation Template", {"name": ["like", f"%({code})%"]}, "name"
		)
		if not tpl:
			unmatched.append({"test_code": code, "reason": "Template not found"})
			continue

		obs_name = frappe.db.get_value(
			"Observation",
			{"specimen": specimen_id, "observation_template": tpl, "docstatus": 0},
			"name",
		)
		if not obs_name:
			unmatched.append({"test_code": code, "template": tpl, "reason": "Draft Observation not found"})
			continue

		obs = frappe.get_doc("Observation", obs_name)
		if obs.permitted_data_type == "Quantity":
			obs.result_data = float(val)
		else:
			obs.result_text = str(val)

		obs.time_of_result = now_datetime()
		if analyzer_name:
			obs.add_comment("Info", _("Received from analyzer: {0}").format(analyzer_name))

		obs.save()
		if int(auto_submit or 0) == 1:
			obs.submit()

		updated.append({"observation": obs.name, "template": tpl, "value": val})

	return {
		"status": "ok",
		"specimen_id": specimen_id,
		"updated_count": len(updated),
		"updated": updated,
		"unmatched": unmatched,
	}
