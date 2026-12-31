# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import frappe

no_cache = 1


def get_context(context):
	# The frontend reads these as globals on `window`. frappe-ui sends
	# csrf_token with every request.
	context.boot = {
		"csrf_token": frappe.sessions.get_csrf_token(),
		"user": frappe.session.user,
	}
