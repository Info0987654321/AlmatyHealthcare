frappe.router.on("change", () => {
    const route = frappe.get_route();
    const hc_map = {
        "healthcare": "/desk/almaty-healthcare/almaty-healthcare",
        "diagnostics": "/desk/almaty-diagnostics/almaty-diagnostics",
        "outpatient": "/desk/almaty-outpatient/almaty-outpatient",
        "emergency": "/desk/almaty-emergency/almaty-emergency",
        "inpatient": "/desk/almaty-inpatient/almaty-inpatient",
        "rehabilitation": "/desk/almaty-rehabilitation/almaty-rehabilitation",
        "insurance": "/desk/almaty-insurance/almaty-insurance",
        "healthcare-setup": "/desk/almaty-setup/almaty-setup"
    };

    if (route[0] === "Workspaces" && route[1]) {
        const key = route[1].toLowerCase();
        if (hc_map[key]) {
            window.history.replaceState(null, "", hc_map[key]);
            frappe.set_route(hc_map[key]);
        }
    }
});
