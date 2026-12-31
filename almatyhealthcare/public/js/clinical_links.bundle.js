// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
// For license information, please see license.txt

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
            if ((frm.doc.docstatus === 0 || frm.doc.docstatus === 1)) {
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
// === Интерактивная 24-часовая сетка назначений ОРИТ (08:00 - 08:00) ===
frappe.ui.form.on("ICU Intensive Care Sheet", {
    refresh(frm) {
        render_icu_med_grid(frm);
    },
    drug_prescription_add(frm) {
        render_icu_med_grid(frm);
    },
    drug_prescription_remove(frm) {
        render_icu_med_grid(frm);
    }
});

frappe.ui.form.on("ICU Medication Order", {
    medication(frm) { render_icu_med_grid(frm); },
    dosage(frm) { render_icu_med_grid(frm); },
    rate(frm) { render_icu_med_grid(frm); }
});

function render_icu_med_grid(frm) {
    if (!frm.fields_dict.icu_med_grid_html) return;

    const hours = [
        "08", "09", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19",
        "20", "21", "22", "23", "00", "01", "02", "03", "04", "05", "06", "07", "08*"
    ];

    // Ищем точное имя Link-поля лекарства в таблице
    const grid = frm.fields_dict.drug_prescription && frm.fields_dict.drug_prescription.grid;
    const link_field = grid && grid.docfields.find(f => f.fieldtype === "Link");
    const med_fieldname = link_field ? link_field.fieldname : "medication";

    const rows = frm.doc.drug_prescription || [];
    let th_hours = hours.map(h => `<th style="padding: 5px 2px; text-align: center; font-size: 11px; border: 1px solid #cbd5e1; background: #f1f5f9; min-width: 26px;">${h}</th>`).join("");

    let tbody = rows.length ? rows.map((row, idx) => {
        let match = (row.comment || "").match(/\[HOURS:(.*?)\]/);
        let active_hours = match ? match[1].split(",") : [];

        let tds = hours.map(h => {
            let is_active = active_hours.includes(h);
            let bg = is_active ? "#fde047" : "#ffffff";
            let mark = is_active ? "●" : "";
            return `<td class="icu-hour-cell" data-idx="${idx}" data-hour="${h}" 
                style="cursor: pointer; text-align: center; border: 1px solid #cbd5e1; background: ${bg}; font-weight: bold; color: #1e293b; user-select: none;">
                ${mark}
            </td>`;
        }).join("");

        // Берем название препарата из найденного поля или любого непустого строкового поля
        let drug_name = (row[med_fieldname] || row.medication || row.drug_name || row.drug_code || row.medication_name || "Нажмите, чтобы выбрать препарат").replace(/^Стандартная\s+/i, "").replace(/\s+1Unit$/i, "");
        let dosage = [row.dosage, row.rate ? `${row.rate} мл/ч` : ""].filter(Boolean).join(" | ");
        let del_btn = (frm.doc.docstatus === 0 || frm.doc.docstatus === 1)
            ? `<span class="icu-del-row" data-idx="${idx}" title="Удалить" style="cursor: pointer; color: #ef4444; float: right; font-weight: bold; padding-left: 6px;">✕</span>`
            : "";

        return `
            <tr>
                <td class="icu-edit-row" data-idx="${idx}" title="Нажмите, чтобы изменить препарат или дозу"
                    style="cursor: pointer; padding: 6px 8px; border: 1px solid #cbd5e1; background: #fff; font-size: 12px; min-width: 210px; position: sticky; left: 0; z-index: 1;">
                    ${del_btn}<b>${drug_name}</b><br><span style="color: #64748b; font-size: 11px;">${dosage || "Указать дозу..."}</span>
                </td>
                ${tds}
            </tr>
        `;
    }).join("") : `
        <tr>
            <td colspan="26" style="padding: 16px; text-align: center; color: #64748b; font-size: 13px;">
                Назначений пока нет. Нажмите <b>«+ Добавить препарат»</b>.
            </td>
        </tr>
    `;

    let add_btn = (frm.doc.docstatus === 0 || frm.doc.docstatus === 1)
        ? `<div style="margin-bottom: 10px;">
               <button type="button" class="btn btn-xs btn-primary icu-add-med-btn">+ Добавить препарат</button>
           </div>`
        : "";

    let html = `
        ${add_btn}
        <div style="overflow-x: auto; margin-bottom: 15px; border: 1px solid #cbd5e1; border-radius: 6px;">
            <table ondragstart="return false;" style="width: 100%; border-collapse: collapse; background: #fff;">
                <thead>
                    <tr>
                        <th style="padding: 6px 8px; text-align: left; font-size: 12px; border: 1px solid #cbd5e1; background: #f1f5f9; position: sticky; left: 0; z-index: 2;">
                            Назначение / Доза (клик для ред.)
                        </th>
                        ${th_hours}
                    </tr>
                </thead>
                <tbody>${tbody}</tbody>
            </table>
        </div>
    `;

    const $wrapper = frm.fields_dict.icu_med_grid_html.$wrapper;
    $wrapper.html(html);

    if ((frm.doc.docstatus === 0 || frm.doc.docstatus === 1)) {
        const open_med_dialog = (existing_row) => {
            let d = new frappe.ui.Dialog({
                title: existing_row ? "Редактировать назначение" : "Добавить препарат",
                fields: [
                    { label: "Препарат", fieldname: "med", fieldtype: "Link", options: "Medication", reqd: 1, default: existing_row ? (existing_row[med_fieldname] || existing_row.medication) : "" },
                    { label: "Дозировка и путь введения", fieldname: "dosage", fieldtype: "Data", default: existing_row ? existing_row.dosage : "", placeholder: "Напр.: 1.0 г в/в кап." },
                    { label: "Скорость инфузии (мл/ч)", fieldname: "rate", fieldtype: "Data", default: existing_row ? existing_row.rate : "", placeholder: "Необязательно" }
                ],
                primary_action_label: "Сохранить",
                primary_action(values) {
                    let target = existing_row || frm.add_child("drug_prescription");
                    frappe.model.set_value(target.doctype, target.name, med_fieldname, values.med);
                    frappe.model.set_value(target.doctype, target.name, "dosage", values.dosage);
                    frappe.model.set_value(target.doctype, target.name, "rate", values.rate);
                    frm.refresh_field("drug_prescription");
                    render_icu_med_grid(frm);
                    d.hide();
                }
            });
            d.show();
        };

        // Добавление новой строки
        $wrapper.find(".icu-add-med-btn").on("click", () => open_med_dialog(null));

        // Редактирование при клике по левой ячейке с препаратом
        $wrapper.find(".icu-edit-row").on("click", function (e) {
            if ($(e.target).hasClass("icu-del-row")) return;
            const idx = $(this).data("idx");
            open_med_dialog(frm.doc.drug_prescription[idx]);
        });

        // Удаление строки
        $wrapper.find(".icu-del-row").on("click", function (e) {
            e.stopPropagation();
            const idx = $(this).data("idx");
            const row = frm.doc.drug_prescription[idx];
            frappe.model.clear_doc(row.doctype, row.name);
            frm.refresh_field("drug_prescription");
            render_icu_med_grid(frm);
        });

        // Клик по ячейке часа
        let is_d = false, d_mode = true, d_idx = null, d_st = null, d_cur = null;
    const apply_rng = (idx, c1, c2, md) => {
        const r = frm.doc.drug_prescription[idx]; if (!r) return;
        let cm = r.comment || "", m = cm.match(/\[HOURS:(.*?)\]/);
        let ah = m ? m[1].split(",").filter(Boolean) : [];
        const [a, b] = [Math.min(c1, c2), Math.max(c1, c2)];
        for (let c = a; c <= b; c++) {
            const h = hours[c];
            if (md) { if (!ah.includes(h)) ah.push(h); } else { ah = ah.filter(x => x !== h); }
        }
        let cl = cm.replace(/\[HOURS:.*?\]/, "").trim();
        let tg = ah.length ? `[HOURS:${ah.join(",")}]` : "";
        frappe.model.set_value(r.doctype, r.name, "comment", `${cl} ${tg}`.trim());
        render_icu_med_grid(frm);
    };
    $wrapper.find(".icu-hour-cell").on("mousedown", function (e) {
        if (e.button !== 0) return; e.preventDefault(); is_d = true;
        d_idx = Number($(this).attr("data-idx")); d_st = hours.indexOf($(this).attr("data-hour")); d_cur = d_st;
        const m = (frm.doc.drug_prescription[d_idx].comment || "").match(/\[HOURS:(.*?)\]/);
        d_mode = !(m ? m[1].split(",").filter(Boolean) : []).includes(hours[d_st]);
        $(this).css("outline", "2px solid #2563eb");
    });
    $(document).off("mousemove.icudrag mouseup.icudrag").on("mousemove.icudrag", function (e) {
        if (!is_d) return;
        const el = document.elementFromPoint(e.clientX, e.clientY), cell = el ? el.closest(".icu-hour-cell") : null;
        if (cell && Number(cell.getAttribute("data-idx")) === d_idx) d_cur = hours.indexOf(cell.getAttribute("data-hour"));
        const [a, b] = [Math.min(d_st, d_cur), Math.max(d_st, d_cur)];
        $wrapper.find(`.icu-hour-cell[data-idx="${d_idx}"]`).each(function () {
            const c = hours.indexOf($(this).attr("data-hour"));
            $(this).css("outline", (c >= a && c <= b) ? "2px solid #2563eb" : "none");
        });
    }).on("mouseup.icudrag", function () {
        if (!is_d) return; is_d = false; apply_rng(d_idx, d_st, d_cur, d_mode);
    });

    

        // Клик по ячейке часа
        
    }
}

})();
