$(function () {
    const current_lang = (window.frappe && frappe.boot && frappe.boot.lang) ? frappe.boot.lang : 'ru';
    const langs = [
        { code: 'kk', short: 'ҚАЗ', name: 'Қазақша' },
        { code: 'ru', short: 'РУС', name: 'Русский' },
        { code: 'en', short: 'ENG', name: 'English' }
    ];

    const injectIntoPopover = () => {
        if ($('#almaty-profile-lang').length) return;
        const targetItem = $('a, button, li, [role="menuitem"]').filter((_, el) => {
            const txt = $(el).text().replace(/\s+/g, ' ').trim();
            return /^(My Settings|Мои настройки|Менің баптауларым)$/.test(txt);
        }).first();

        if (!targetItem.length) return;
        const container = targetItem.parent();
        if (!container.length || container.find('#almaty-profile-lang').length) return;

        const btns = langs.map(l => `
            <button type="button" class="almaty-lang-opt" data-lang="${l.code}" style="flex:1;padding:4px 6px;font-size:11px;border-radius:6px;border:1px solid ${l.code === current_lang ? '#111827' : '#e5e7eb'};background:${l.code === current_lang ? '#111827' : '#fff'};color:${l.code === current_lang ? '#fff' : '#374151'};font-weight:${l.code === current_lang ? '700' : '500'};cursor:pointer;">
                ${l.short}
            </button>`).join('');

        const block = $(`
            <div id="almaty-profile-lang" translate="no" class="notranslate" style="padding:8px 10px;border-bottom:1px solid #f1f5f9;margin-bottom:4px;">
                <div style="font-size:11px;color:#64748b;margin-bottom:5px;font-weight:600;">🌐 Язык / Тіл / Language</div>
                <div style="display:flex;gap:5px;flex-wrap:wrap;">${btns}</div>
            </div>`);

        container.prepend(block);
        block.on('click', '.almaty-lang-opt', function (e) {
            e.preventDefault();
            e.stopPropagation();
            const selected = $(this).data('lang');
            if (selected === current_lang) return;
            frappe.call({
                method: 'almatyhealthcare.api.locale.switch_language',
                args: { lang: selected },
                callback: () => { localStorage.clear(); sessionStorage.clear(); window.location.reload(); }
            });
        });
    };

    injectIntoPopover();
    setTimeout(injectIntoPopover, 600);
    $(document).on('click', () => setTimeout(injectIntoPopover, 50));
});
