from healthcare.healthcare.doctype.diagnostic_report.diagnostic_report import DiagnosticReport
import frappe


class CustomDiagnosticReport(DiagnosticReport):
	@property
	def sales_invoice_status(self):
		if self.ref_doctype and self.docname:
			return frappe.db.get_value(self.ref_doctype, self.docname, "status")
		return None
