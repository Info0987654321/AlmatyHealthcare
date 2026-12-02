(function () {
    const FORMS = [
        { label: "ICU Intensive Care Sheet", doctype: "ICU Intensive Care Sheet", bedField: "service_unit" },
        { label: "Operation Protocol", doctype: "Operation Protocol" },
        { label: "Anesthesia Record", doctype: "Anesthesia Record" },
        { label: "Pretransfusion Epicrisis", doctype: "Pretransfusion Epicrisis" },
        { label: "Transfusion Protocol", doctype: "Transfusion Protocol" }
    ];

    frappe.ui.form.on("Inpatient Record", {
        refresh: function (frm) {
            if (frm.is_new()) return;
            FORMS.forEach((item) => {
                frm.add_custom_button(__(item.label), function () {
                    const defaults = {
                        patient: frm.doc.patient,
                        inpatient_record: frm.doc.name
                    };
                    if (item.bedField && frm.doc.service_unit) {
                        defaults[item.bedField] = frm.doc.service_unit;
                    }
                    frappe.new_doc(item.doctype, defaults);
                }, __("ICU / Surgery Protocols"));
            });
        }
    });

    frappe.ui.form.on("ICU Intensive Care Sheet", {
        setup: function (frm) {
            frm.set_query("service_unit", function () {
                return { filters: { service_unit_type: "ICU Ward", is_group: 0 } };
            });
        },
        onload: function (frm) {
            if (!frm.is_new()) return;
            if (!frm.doc.sheet_date) {
                frm.set_value("sheet_date", frappe.datetime.get_today());
            }
            if (!frm.doc.intensivist) {
                frappe.db.get_value("Healthcare Practitioner", { user_id: frappe.session.user }, "name", (r) => {
                    if (r && r.name) frm.set_value("intensivist", r.name);
                });
            }
        },
        refresh: function (frm) {
            if (frm.doc.docstatus === 0) {
                frm.add_custom_button(__("Fill 24h shift hours"), function () {
                    if ((frm.doc.hourly_monitoring || []).length > 0) {
                        frappe.msgprint("Hourly table is already filled.");
                        return;
                    }
                    const hours = ["08:00","09:00","10:00","11:00","12:00","13:00","14:00","15:00","16:00","17:00","18:00","19:00","20:00","21:00","22:00","23:00","00:00","01:00","02:00","03:00","04:00","05:00","06:00","07:00"];
                    hours.forEach((h) => {
                        let row = frm.add_child("hourly_monitoring");
                        row.hour_time = h;
                    });
                    frm.refresh_field("hourly_monitoring");
                });
            }
        }
    });

    frappe.ui.form.on("ICU Hourly Monitoring Item", {
        infusion_ml: function (frm) { recalc_balance(frm); },
        diuresis_ml: function (frm) { recalc_balance(frm); },
        hourly_monitoring_remove: function (frm) { recalc_balance(frm); }
    });

    function recalc_balance(frm) {
        let total_in = 0, total_out = 0;
        (frm.doc.hourly_monitoring || []).forEach((row) => {
            total_in += (row.infusion_ml || 0);
            total_out += (row.diuresis_ml || 0);
        });
        frm.set_value("total_in_ml", total_in);
        frm.set_value("total_out_ml", total_out);
        frm.set_value("water_balance_ml", total_in - total_out);
    }
})();
