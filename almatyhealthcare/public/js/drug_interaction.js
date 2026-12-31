// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
// For license information, please see license.txt

function run_drug_interaction_check(frm, drugs, diagnoses) {
    if (!drugs.length) {
        frappe.msgprint(__("Please add medications to the order table first."));
        return;
    }

    frappe.show_alert({ message: __("AI is analyzing drug interactions..."), indicator: "blue" });

    frappe.call({
        method: "almatyhealthcare.api.drug_interaction.check_interactions",
        args: {
            patient: frm.doc.patient || "",
            drugs: JSON.stringify(drugs),
            diagnoses: diagnoses.join(", ")
        },
        callback(r) {
            if (!r.message) return;
            const formatted = frappe.markdown(r.message);
            frappe.msgprint({
                title: __("🤖 Заключение ИИ-фармаколога"),
                indicator: "blue",
                message: `<div style="font-size:13.5px; line-height:1.55;">${formatted}</div>
                          <hr><div class="text-muted small">Примечание: справочная информация ИИ. Окончательное решение принимает лечащий врач.</div>`
            });
        }
    });
}

frappe.ui.form.on("Patient Encounter", {
    refresh(frm) {
        frm.add_custom_button(__("Check Compatibility (AI)"), () => {
            const drugs = (frm.doc.drug_prescription || [])
                .map(row => `${row.medication || row.drug_name || row.drug_code} (${row.dosage || ""})`)
                .filter(Boolean);
            const diagnoses = (frm.doc.diagnosis || [])
                .map(row => row.diagnosis)
                .filter(Boolean);
            run_drug_interaction_check(frm, drugs, diagnoses);
        }, __("AI Assistant"));
    }
});

frappe.ui.form.on("Inpatient Medication Order", {
    refresh(frm) {
        frm.add_custom_button(__("Check Compatibility (AI)"), () => {
            const drugs = (frm.doc.medication_orders || [])
                .map(row => `${row.drug_name || row.drug} (${row.dosage || ""})`)
                .filter(Boolean);
            run_drug_interaction_check(frm, drugs, []);
        }, __("AI Assistant"));
    }
});
