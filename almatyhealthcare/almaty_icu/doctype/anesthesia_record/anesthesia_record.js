// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
// For license information, please see license.txt

frappe.ui.form.on('Anesthesia Record', {
    refresh(frm) {
        if (!frm.is_new()) {
            frm.add_custom_button(__('Open 5-min Monitor'), () => {
                window.location.href = `/desk/almaty-icu/icu-monitor#/anesthesia/${frm.doc.name}`;
            }).addClass('btn-primary');
        }
    }
});
