// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
// For license information, please see license.txt

(function () {
    const EDS_DOCTYPES = ["Patient Encounter", "Discharge Summary"];

    function signWithNCALayer(base64Data) {
        return new Promise((resolve, reject) => {
            const ws = new WebSocket("wss://127.0.0.1:13579/");
            let settled = false;

            ws.onopen = function () {
                const request = {
                    module: "kz.gov.pki.knca.commonUtils",
                    method: "createCAdESFromBase64",
                    args: ["PKCS12", "SIGNATURE", base64Data, true]
                };
                ws.send(JSON.stringify(request));
            };

            ws.onmessage = function (event) {
                if (settled) return;
                settled = true;
                try {
                    const res = JSON.parse(event.data);
                    ws.close();
                    if (res.code === "200" && res.responseObject) {
                        resolve(res.responseObject);
                    } else {
                        reject(res.message || "Signing cancelled by user");
                    }
                } catch (e) {
                    reject("NCALayer response error");
                }
            };

            ws.onerror = function () {
                if (settled) return;
                settled = true;
                reject("Не удалось подключиться к NCALayer. Убедитесь, что программа NCALayer запущена на вашем компьютере.");
            };
        });
    }

    EDS_DOCTYPES.forEach((dt) => {
        frappe.ui.form.on(dt, {
            refresh: function (frm) {
                if (frm.doc.docstatus !== 1) return;

                if (frm.doc.eds_signed) {
                    frm.dashboard.set_headline_alert(
                        `<span class="indicator green">Подписано ЭЦП (НУЦ РК): ${frappe.utils.escape_html(frm.doc.eds_signed_by || "")}</span>`
                    );
                    return;
                }

                frm.add_custom_button(__("Sign via NCALayer (PC)"), async function () {
                    try {
                        frappe.dom.freeze("Preparing document and waiting for NCALayer...");
                        const r = await frappe.call({
                            method: "almatyhealthcare.api.eds.get_document_payload_for_signing",
                            args: { doctype: frm.doctype, docname: frm.docname }
                        });

                        const base64Data = btoa(unescape(encodeURIComponent(r.message)));
                        const cmsSignature = await signWithNCALayer(base64Data);

                        const saveRes = await frappe.call({
                            method: "almatyhealthcare.api.eds.save_eds_signature",
                            args: {
                                doctype: frm.doctype,
                                docname: frm.docname,
                                signature: cmsSignature
                            }
                        });

                        frappe.dom.unfreeze();
                        if (saveRes.message && saveRes.message.status === "ok") {
                            frappe.show_alert({ message: "Document successfully signed with EDS!", indicator: "green" });
                            frm.reload_doc();
                        }
                    } catch (err) {
                        frappe.dom.unfreeze();
                        frappe.msgprint({
                            title: "EDS Signing (NCALayer)",
                            message: String(err),
                            indicator: "orange"
                        });
                    }
                }, __("Sign with EDS"));
            }
        });
    });
})();

