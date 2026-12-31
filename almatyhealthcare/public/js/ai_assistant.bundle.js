// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
// For license information, please see license.txt

$(document).ready(function () {
    // 1. Кнопка ИИ-помощника в правом нижнем углу
    if (!$('#almaty-ai-btn').length) {
        const btn = $(`
            <button id="almaty-ai-btn" class="btn btn-primary" style="
                position: fixed; bottom: 20px; right: 20px; z-index: 1050;
                border-radius: 50px; padding: 10px 18px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            ">
                ✨ ${__("AI Assistant")}
            </button>
        `).appendTo('body');

        btn.on('click', function () {
            let current_doctype = (typeof cur_frm !== 'undefined' && cur_frm && cur_frm.doc) ? cur_frm.doc.doctype : null;
            let current_docname = (typeof cur_frm !== 'undefined' && cur_frm && cur_frm.doc) ? cur_frm.doc.name : null;

            let d = new frappe.ui.Dialog({
                title: __("Almaty Healthcare AI Assistant"),
                fields: [
                    {
                        label: __("Your question or task"),
                        fieldname: 'prompt',
                        fieldtype: 'Small Text',
                        reqd: 1,
                        description: current_doctype ? `${__("Context")}: ${__(current_doctype)} (${current_docname})` : __("General mode")
                    },
                    {
                        fieldname: 'response_area',
                        fieldtype: 'HTML'
                    }
                ],
                primary_action_label: __("Send"),
                primary_action(values) {
                    d.fields_dict.response_area.$wrapper.html(`<div class="text-muted">${__("Thinking...")}</div>`);
                    frappe.call({
                        method: 'almatyhealthcare.api.ai_assistant.ask_gemini',
                        args: {
                            prompt: values.prompt,
                            doctype: current_doctype,
                            docname: current_docname
                        },
                        callback: function (r) {
                            if ((r.message || "").replace(/\[ADD_MED:[^\]]+\]/g, "").trim()) {
                                let html_answer = frappe.markdown((r.message || "").replace(/\[ADD_MED:[^\]]+\]/g, "").trim());
                                let wrapper = d.fields_dict.response_area.$wrapper;
                                wrapper.html(`
                                    <div style="display: flex; justify-content: flex-end; margin-top: 8px;">
                                        <button type="button" class="btn btn-xs btn-default almaty-copy-ai-btn">
                                            ${__("Copy answer")}
                                        </button>
                                    </div>
                                    <div class="almaty-ai-output" style="background: var(--bg-light-gray); padding: 12px; border-radius: 8px; margin-top: 6px; max-height: 350px; overflow-y: auto;">
                                        ${html_answer}
                                    </div>
                                `);
                                wrapper.find('.almaty-ai-output').scrollTop(0);
const rawMsg = r.message || ""; const addMatch = rawMsg.match(/\[ADD_MED:([^|\]]+)(?:\|([^\]]*))?\]/);
if (addMatch) {
    const medName = addMatch[1].trim();
    const medInn = (addMatch[2] || '').trim();
    const addBtn = $(`<button type="button" class="btn btn-xs btn-success" style="margin-top:8px; margin-right:6px;">+ Добавить «${frappe.utils.escape_html(medName)}» в справочник</button>`);
    addBtn.on('click', function () {
        addBtn.prop('disabled', true).text('Добавление...');
        frappe.call({
            method: 'almatyhealthcare.api.ai_assistant.add_custom_medication',
            args: { medication_name: medName, inn: medInn },
            callback: function (res) {
                if (res.message) {
                    frappe.show_alert({ message: res.message.message, indicator: 'green' });
                    addBtn.text('Добавлено в справочник ✓');
                }
            }
        });
    });
    wrapper.find('.almaty-copy-ai-btn').before(addBtn);
}
                                wrapper.find('.almaty-copy-ai-btn').on('click', function () {
                                    frappe.utils.copy_to_clipboard((r.message || "").replace(/\[ADD_MED:[^\]]+\]/g, "").trim());
                                });
                            }
                        }
                    });
                }
            });
            d.show();
        });
    }

    // 2. Переключатель языков ҚАЗ | РУС | ENG в правом верхнем углу
    if (!$('#almaty-lang-switcher').length) {
        const current_lang = (window.frappe && frappe.boot && frappe.boot.lang) ? frappe.boot.lang : 'ru';
        const langs = [
            { code: 'kk', label: 'ҚАЗ' },
            { code: 'ru', label: 'РУС' },
            { code: 'en', label: 'ENG' }
        ];

        let options_html = langs.map(l => {
            let active_style = (current_lang === l.code)
                ? 'font-weight: 700; color: #fff; background: #171717;'
                : 'color: #525252; background: transparent;';
            return `<button type="button" class="almaty-lang-item" data-lang="${l.code}" style="
                border-radius: 5px; padding: 3px 8px; font-size: 11px; line-height: 1.2;
                border: none; cursor: pointer; ${active_style}
            ">${l.label}</button>`;
        }).join('');

        const switcher = $(`
            <div id="almaty-lang-switcher" style="
                position: fixed; bottom: 12px; left: 56px; z-index: 1030;
                display: flex; flex-direction: row; align-items: center; justify-content: center; gap: 4px;
                width: 170px;
                background: #ffffff; border: 1px solid #d1d8dd;
                border-radius: 8px; padding: 4px; box-shadow: 0 2px 6px rgba(0,0,0,0.08);
            ">
                ${options_html}
            </div>
        `).appendTo('body');


        switcher.on('click', '.almaty-lang-item', function () {
            const selected_lang = $(this).data('lang');
            if (selected_lang === current_lang) return;

            frappe.call({
                method: 'almatyhealthcare.api.locale.switch_language',
                args: { lang: selected_lang },
                callback: function () {
                    localStorage.clear(); sessionStorage.clear(); localStorage.clear(); sessionStorage.clear(); window.location.reload();
                }
            });
        });
    }
});
