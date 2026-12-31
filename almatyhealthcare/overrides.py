# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

from healthcare.healthcare.doctype.diagnostic_report.diagnostic_report import DiagnosticReport
import frappe


class CustomDiagnosticReport(DiagnosticReport):
	@property
	def sales_invoice_status(self):
		if self.ref_doctype and self.docname:
			return frappe.db.get_value(self.ref_doctype, self.docname, "status")
		return None
