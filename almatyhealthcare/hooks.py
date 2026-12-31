# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

app_name = "almatyhealthcare"
app_title = "Almatyhealthcare"
app_publisher = "Tleubaev Erkin Junusbekovich"
app_description = "Almatyhealthcare"
app_email = "info@almaty.one"
app_license = "Proprietary"

required_apps = ["frappe", "erpnext", "healthcare"]

# Подключаем свои стили и JS для редиректа и брендинга
app_include_css = "/assets/almatyhealthcare/css/almatyhealthcare.css"
#app_include_js = "/assets/almatyhealthcare/js/almatyhealthcare.js"
app_include_js = [
    "/assets/almatyhealthcare/js/almatyhealthcare.js",
    "/assets/almatyhealthcare/js/ai_assistant.bundle.js",
    "/assets/almatyhealthcare/js/ncalayer.bundle.js",
    "clinical_links.bundle.js",
    "/assets/almatyhealthcare/js/lang_switcher.js",
    "/assets/almatyhealthcare/js/pwa_init.js",
]



# Apps
#---------------------------
override_doctype_class = {
	"Diagnostic Report": "almatyhealthcare.overrides.CustomDiagnosticReport"
}

# ------------------
add_to_apps_screen = [
	{
		"name": "almatyhealthcare",
		"logo": "/assets/almatyhealthcare/images/healthcare.svg",
		"title": "Almaty Healthcare",
		"route": "/desk/almaty-healthcare",
	}
]

#------------------
# required_apps = []

# Each item in the list will be shown as an app in the apps page 
#add_to_apps_screen = [
# 	{ "name": "almatyhealthcare", "logo": 
# 		"/assets/almatyhealthcare/logo.png", "title": 
# 		"Almatyhealthcare", "route": "/almatyhealthcare", 
# 		"has_permission": 
# 		"almatyhealthcare.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather 
# than a hook. Author it in Manage Dock on a developer-mode site and 
# press Export to App, and it is written to 
# `almatyhealthcare/dock/almatyhealthcare/almatyhealthcare.json` for git 
# to carry. An app that ships none has no rail: its sidebar gets a 
# switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on 
# its own, says so with `mount_on` on that same record, and its entries 
# are appended to the host's rail. Mounting keeps the companion off the 
# apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/almatyhealthcare/css/almatyhealthcare.css"
# app_include_js = "/assets/almatyhealthcare/js/almatyhealthcare.js"

# include js, css files in header of web template
# web_include_css = "/assets/almatyhealthcare/css/almatyhealthcare.css"
# web_include_js = "/assets/almatyhealthcare/js/almatyhealthcare.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "almatyhealthcare/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
doctype_js = {
    "Patient": "public/js/patient_360.js",
    "Patient Encounter": "public/js/drug_interaction.js",
    "Inpatient Medication Order": "public/js/drug_interaction.js"
}


# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}
doc_events = {
    "Patient": {
        "validate": "almatyhealthcare.patient_validation.validate_patient_iin"
    },
    "Sales Invoice": {
        "on_submit": "almatyhealthcare.utils.medical_bridge.on_sales_invoice_submit",
        "on_cancel": "almatyhealthcare.utils.medical_bridge.on_sales_invoice_cancel"
    },
    "Inpatient Medication Entry": {
        "before_validate": "almatyhealthcare.almaty_inpatient.pharmacy_stock.set_department_warehouse"
    },
    "ICU Intensive Care Sheet": {
        "on_submit": "almatyhealthcare.almaty_inpatient.pharmacy_stock.create_icu_stock_issue"
    }
}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "almatyhealthcare/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "almatyhealthcare.utils.jinja_methods",
# 	"filters": "almatyhealthcare.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "almatyhealthcare.install.before_install"
# after_install = "almatyhealthcare.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "almatyhealthcare.uninstall.before_uninstall"
# after_uninstall = "almatyhealthcare.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "almatyhealthcare.utils.before_app_install"
# after_app_install = "almatyhealthcare.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "almatyhealthcare.utils.before_app_uninstall"
# after_app_uninstall = "almatyhealthcare.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "almatyhealthcare.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "almatyhealthcare.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "almatyhealthcare.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["almatyhealthcare.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"almatyhealthcare.tasks.all"
# 	],
# 	"daily": [
# 		"almatyhealthcare.tasks.daily"
# 	],
# 	"hourly": [
# 		"almatyhealthcare.tasks.hourly"
# 	],
# 	"weekly": [
# 		"almatyhealthcare.tasks.weekly"
# 	],
# 	"monthly": [
# 		"almatyhealthcare.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "almatyhealthcare.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "almatyhealthcare.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "almatyhealthcare.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "almatyhealthcare.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["almatyhealthcare.utils.before_request"]
# after_request = ["almatyhealthcare.utils.after_request"]

# Job Events
# ----------
# before_job = ["almatyhealthcare.utils.before_job"]
# after_job = ["almatyhealthcare.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"almatyhealthcare.auth.validate"
# ]

# on_social_login = "almatyhealthcare.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

fixtures = [
    # 1. Интерфейс, поля, скрипты и печатные формы ТОЛЬКО вашего модуля
    {"dt": "Form Tour", "filters": [["module", "like", "Almaty%"]]},
    {"dt": "Workspace", "filters": [["module", "like", "Almaty%"]]},
    {"dt": "Custom Field", "filters": [["module", "like", "Almaty%"]]},
    {"dt": "Property Setter", "filters": [["module", "like", "Almaty%"]]},
    {"dt": "Client Script", "filters": [["module", "like", "Almaty%"]]},
    {"dt": "Server Script", "filters": [["module", "like", "Almaty%"]]},
    {"dt": "Print Format", "filters": [["module", "like", "Almaty%"]]},
    {"dt": "Sidebar", "filters": [["app", "=", "almatyhealthcare"]]},
    {"dt": "Report", "filters": [["module", "like", "Almaty%"]]},

    # 2. Права и роли медицинского персонала (актуальный английский стандарт)
    {
        "dt": "Role",
        "filters": [["name", "in", [
            "Healthcare Receptionist", "Physician", "Nursing User", "Laboratory User",
            "Gynecologist", "Neurologist", "Urologist", "Therapist",
            "Surgeon", "OT Nurse", "ICU Doctor", "ICU Nurse",
            "Emergency Doctor", "Emergency Nurse", "Ward Physician", "Ward Nurse"
        ]]]
    },
    {
        "dt": "Custom DocPerm",
        "filters": [["role", "in", [
            "Healthcare Receptionist", "Physician", "Nursing User", "Laboratory User",
            "Surgeon", "OT Nurse", "ICU Doctor", "ICU Nurse",
            "Emergency Doctor", "Emergency Nurse", "Ward Physician", "Ward Nurse"
        ]]]
    },
    {
        "dt": "Role Profile",
        "filters": [["name", "in", [
            "Clinic: Chief Doctor", "Clinic: Doctor", "Clinic: Nurse",
            "Clinic: Lab Technician", "Clinic: Receptionist",
            "Clinic: Gynecologist", "Clinic: Neurologist", "Clinic: Urologist", "Clinic: Therapist",
            "Emergency: Doctor", "Emergency: Nurse",
            "ICU: Doctor", "ICU: Nurse", "Surgery: Doctor"
        ]]]
    },
    {
        "dt": "Module Profile",
        "filters": [["name", "in", [
            "Clinic: Chief Doctor", "Clinic: Medical Staff", "Clinic: Lab Staff",
            "Emergency Staff", "Emergency Doctor Staff", "ICU Staff", "Surgery Staff"
        ]]]
    },


    # 3. Медицинские справочники (без общих услуг бухгалтерии)
    "Medical Department",
    "Healthcare Service Unit Type",
    "Sample Type",
    "Appointment Type",
    {"dt": "Item Group", "filters": [["name", "in", ["Services", "Laboratory", "Diagnostics"]]]},

    {
        "dt": "Item",
        "filters": [["item_group", "in", ["Laboratory", "Diagnostics"]]]
    },
    "Lab Test Template"
]
#------------------
after_migrate = ["almatyhealthcare.seed_rk.run"]


web_include_js = ["/assets/almatyhealthcare/js/pwa_init.js"]

# Load the frontend on every path under /almatyhealthcare
website_route_rules = [
	{"from_route": "/almatyhealthcare/<path:app_path>", "to_route": "almatyhealthcare"},
]
