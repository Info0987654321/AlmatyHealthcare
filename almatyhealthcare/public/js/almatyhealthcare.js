// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
// For license information, please see license.txt

frappe.router.on("change", () => {
    const route = frappe.get_route();
    const hc_map = {
        "healthcare": "/desk/almaty-healthcare/almaty-healthcare",
        "diagnostics": "/desk/almaty-diagnostics/almaty-diagnostics",
        "outpatient": "/desk/almaty-outpatient/almaty-outpatient",
        "emergency": "/desk/almaty-emergency/almaty-emergency",
        "inpatient": "/desk/almaty-inpatient/almaty-inpatient",
        "rehabilitation": "/desk/almaty-rehabilitation/almaty-rehabilitation",
        "insurance": "/desk/almaty-insurance/almaty-insurance",
        "healthcare-setup": "/desk/almaty-setup/almaty-setup"
    };

    const raw_key = (route[0] === "Workspaces" ? route[1] : route[0]) || "";
    const key = raw_key.toLowerCase();
    if (hc_map[key]) {
        window.history.replaceState(null, "", hc_map[key]);
        frappe.set_route(hc_map[key]);
    }
});


const ALMATY_TOURS = {
    "Patient": "Patient Registration Tour",
    "Patient Appointment": "Appointment Booking Tour",
    "Patient Encounter": "Clinical Encounter Tour",
    "Healthcare Service Unit": "Service Unit Setup Tour"
};

Object.keys(ALMATY_TOURS).forEach(dt => {
    frappe.ui.form.on(dt, {
        refresh(frm) {
            frm.add_custom_button(__("Help Tour"), () => {
                frm.tour.init({ tour_name: ALMATY_TOURS[dt] }).then(() => {
                    frm.tour.start();
                });
            }).addClass("btn-info");
        }
    });
});
