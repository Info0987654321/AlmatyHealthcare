(function () {
    const FORMS = [
        { label: "Лист интенсивной терапии ОРИТ", doctype: "ICU Intensive Care Sheet", bedField: "service_unit" },
        { label: "Протокол операции", doctype: "Operation Protocol" },
        { label: "Наркозная карта", doctype: "Anesthesia Record" },
        { label: "Претрансфузионный эпикриз", doctype: "Pretransfusion Epicrisis" },
        { label: "Протокол трансфузии", doctype: "Transfusion Protocol" }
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
                }, __("Протоколы ОРИТ / Хирургии"));
            });
        }
    });

    frappe.ui.form.on("ICU Intensive Care Sheet", {
        setup: function (frm) {
            frm.set_query("service_unit", function () {
                return { filters: { service_unit_type: "ICU Ward", is_group: 0 } };
            });
        },
        total_in_ml: function (frm) {
            frm.set_value("water_balance_ml", (frm.doc.total_in_ml || 0) - (frm.doc.total_out_ml || 0));
        },
        total_out_ml: function (frm) {
            frm.set_value("water_balance_ml", (frm.doc.total_in_ml || 0) - (frm.doc.total_out_ml || 0));
        }
    });
})();
