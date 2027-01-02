$(function () {
    const current_lang = (window.frappe && frappe.boot && frappe.boot.lang) ? frappe.boot.lang : 'ru';
    const langs = [
        { code: 'kk', short: 'ҚАЗ', name: 'Қазақша' },
        { code: 'ru', short: 'РУС', name: 'Русский' },
        { code: 'en', short: 'ENG', name: 'English' }
    ];
    const cur = langs.find(l => l.code === current_lang) || langs[1];

    const openLangDialog = () => {
        const d = new frappe.ui.Dialog({ title: '🌐 Язык / Тіл / Language', fields: [{ fieldtype: 'HTML', fieldname: 'list' }] });
        const html = langs.map(l => `<div class="almaty-lang-row" data-lang="${l.code}" style="display:flex;justify-content:space-between;align-items:center;padding:10px 14px;margin-bottom:6px;border:1px solid ${l.code === current_lang ? '#111827' : '#e5e7eb'};border-radius:8px;cursor:pointer;background:${l.code === current_lang ? '#f8fafc' : '#fff'};"><div><div style="font-weight:600;font-size:13px;">${l.name}</div><div style="font-size:11px;color:#64748b;">${l.short}</div></div><span>${l.code === current_lang ? '✔' : '›'}</span></div>`).join('');
        d.fields_dict.list.$wrapper.html(html).on('click', '.almaty-lang-row', function () {
            const sel = $(this).data('lang');
            d.hide();
            if (sel !== current_lang) frappe.call({ method: 'almatyhealthcare.api.locale.switch_language', args: { lang: sel }, callback: () => { localStorage.clear(); sessionStorage.clear(); window.location.reload(); } });
        });
        d.show();
    };
    const inject = () => {
        if ($('#almaty-profile-lang').length) return;
        const target = $('a, button, li, [role="menuitem"]').filter((_, el) => /^(My Settings|Мои настройки|Менің баптауларым)$/.test($(el).text().replace(/\s+/g, ' ').trim())).first();
        if (!target.length) return;
        const row = target.clone().attr('id', 'almaty-profile-lang').attr('translate', 'no').addClass('notranslate');
        row.html(`<span style="display:flex;justify-content:space-between;align-items:center;width:100%;"><span>🌐 Язык / Тіл</span><span style="font-size:11px;font-weight:700;color:#475569;background:#f1f5f9;padding:2px 6px;border-radius:5px;">${cur.short}</span></span>`);
        row.off('click').on('click', e => { e.preventDefault(); e.stopPropagation(); openLangDialog(); });
        target.before(row);
    };

    inject(); setTimeout(inject, 600);
    $(document).on('click', () => setTimeout(inject, 50));
});
