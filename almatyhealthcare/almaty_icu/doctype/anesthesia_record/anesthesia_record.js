frappe.ui.form.on('Anesthesia Record', {
    refresh(frm) {
        if (!frm.is_new()) {
            frm.add_custom_button(__('Open 5-min Monitor'), () => {
                window.location.href = `/desk/almaty-icu/icu-monitor#/anesthesia/${frm.doc.name}`;
            }).addClass('btn-primary');
        }
    }
});
