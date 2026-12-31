// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
// For license information, please see license.txt

frappe.ui.form.on("Patient", {
    refresh(frm) {
        if (frm.is_new()) return;

        frm.add_custom_button(__("Refresh 360° Summary"), () => {
            render_patient_360(frm);
        }, __("Medical Record"));

        render_patient_360(frm);
    }
});

function render_patient_360(frm) {
    frappe.call({
        method: "almatyhealthcare.api.patient_360.get_patient_360_data",
        args: { patient: frm.doc.name },
        callback(r) {
            if (!r.message) return;
            const data = r.message;

            frm.$wrapper.find(".almaty-patient-360-box").remove();

            const allergyHtml = data.allergies
                ? `<div class="alert alert-danger" style="margin-bottom:12px; padding:10px 14px;">
                     <strong>⚠️ АЛЛЕРГОАНАМНЕЗ:</strong> ${frappe.utils.escape_html(data.allergies)}
                   </div>`
                : `<div class="text-muted small" style="margin-bottom:10px;">Аллергии в карте не отмечены</div>`;

            let inpatientHtml = `<span class="indicator-pill green">Амбулаторно</span>`;
            if (data.inpatient) {
                const unitInfo = data.inpatient.service_unit ? ` • ${frappe.utils.escape_html(data.inpatient.service_unit)}` : "";
                inpatientHtml = `<a href="/app/inpatient-record/${data.inpatient.name}" class="indicator-pill red" style="text-decoration:none;">
                     🏥 Стационар: ${frappe.utils.escape_html(data.inpatient.status)}${unitInfo} (${data.inpatient.name})
                   </a>`;
            }

            const v = data.vitals;
            let bpText = "-/- мм рт.ст.";
            if (v) {
                if (v.bp) {
                    bpText = String(v.bp).includes("mmHg") || String(v.bp).includes("мм") ? v.bp : `${v.bp} мм рт.ст.`;
                } else if (v.bp_systolic || v.bp_diastolic) {
                    bpText = `${v.bp_systolic || "-"}/${v.bp_diastolic || "-"} мм рт.ст.`;
                }
            }
            const spo2Val = v ? (v.spo2 || v.oxygen_saturation || "-") : "-";

            const vitalsHtml = v
                ? `<div style="display:flex; gap:15px; flex-wrap:wrap; font-size:13px;">
                     <div><b>АД:</b> ${frappe.utils.escape_html(String(bpText))}</div>
                     <div><b>Пульс:</b> ${v.pulse || "-"} уд/мин</div>
                     <div><b>Темп.:</b> ${v.temperature || "-"} °C</div>
                     <div><b>SpO2:</b> ${spo2Val} %</div>
                     <div class="text-muted">(${v.signs_date || ""})</div>
                   </div>`
                : `<span class="text-muted small">Нет данных о витальных показателях</span>`;

            const diagHtml = data.diagnoses && data.diagnoses.length
                ? data.diagnoses.map(d => `<span class="badge badge-light" style="border:1px solid #d1d8dd; margin:2px; font-size:12px;">${frappe.utils.escape_html(d)}</span>`).join("")
                : `<span class="text-muted small">Диагнозы не зафиксированы</span>`;

            const medsHtml = data.medications && data.medications.length
                ? `<ul style="padding-left:18px; margin:0; font-size:12.5px;">` +
                  data.medications.map(m =>
                      `<li><span class="badge badge-secondary" style="font-size:10px; margin-right:4px;">${frappe.utils.escape_html(m.source || "")}</span><b>${frappe.utils.escape_html(m.drug)}</b> — ${frappe.utils.escape_html(m.dosage)} (${frappe.utils.escape_html(m.period)}) <span class="text-muted">[${m.date}]</span></li>`
                  ).join("") +
                  `</ul>`
                : `<span class="text-muted small">Активных назначений нет</span>`;

            const timelineHtml = data.timeline && data.timeline.length
                ? data.timeline.map(t => `
                    <div style="display:flex; justify-content:space-between; align-items:center; padding:6px 0; border-bottom:1px solid #f0f4f7; font-size:12.5px;">
                        <div>
                            <span class="indicator-pill ${t.badge}" style="margin-right:6px;">${t.type}</span>
                            <a href="/app/${frappe.router.slug(t.doctype)}/${t.name}"><b>${frappe.utils.escape_html(t.title)}</b></a>
                            ${t.details ? `<span class="text-muted"> — ${frappe.utils.escape_html(t.details)}</span>` : ""}
                        </div>
                        <span class="text-muted" style="white-space:nowrap; margin-left:10px;">${t.date}</span>
                    </div>
                  `).join("")
                : `<span class="text-muted small">История обращений пуста</span>`;

            const html = `
                <div class="almaty-patient-360-box" style="background:#fff; border:1px solid #d1d8dd; border-radius:8px; padding:16px; margin-bottom:16px; box-shadow:0 1px 3px rgba(0,0,0,0.04);">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                        <h5 style="margin:0; font-weight:600;">🩺 Сводная клиническая карта (Patient 360°)</h5>
                        ${inpatientHtml}
                    </div>
                    ${allergyHtml}
                    <div style="background:#f8fafc; border-radius:6px; padding:10px 12px; margin-bottom:12px;">
                        <div class="text-muted small" style="margin-bottom:4px; font-weight:600;">ПОСЛЕДНИЕ ПОКАЗАТЕЛИ ЖИЗНЕННЫХ ФУНКЦИЙ</div>
                        ${vitalsHtml}
                    </div>
                    <div class="row" style="margin-bottom:12px;">
                        <div class="col-md-6">
                            <div class="text-muted small" style="margin-bottom:4px; font-weight:600;">ДИАГНОЗЫ (МКБ-10)</div>
                            ${diagHtml}
                        </div>
                        <div class="col-md-6">
                            <div class="text-muted small" style="margin-bottom:4px; font-weight:600;">НЕДАВНИЕ НАЗНАЧЕНИЯ</div>
                            ${medsHtml}
                        </div>
                    </div>
                    <div>
                        <div class="text-muted small" style="margin-bottom:4px; font-weight:600;">ХРОНОЛОГИЧЕСКАЯ ЛЕНТА СОБЫТИЙ</div>
                        <div style="max-height:220px; overflow-y:auto;">${timelineHtml}</div>
                    </div>
                </div>
            `;

            frm.$wrapper.find(".form-layout").prepend(html);
        }
    });
}
