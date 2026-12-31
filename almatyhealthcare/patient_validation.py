# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
# For license information, please see license.txt

import datetime
import frappe

def validate_patient_iin(doc, method=None):
    if doc.get("no_iin"):
        doc.uid = None
        return

    iin = (doc.get("uid") or "").strip()
    if not iin:
        frappe.throw("Please enter a 12-digit IIN (UID) or check 'No IIN'.")

    if len(iin) != 12 or not iin.isdigit():
        frappe.throw("IIN must contain exactly 12 digits.")

    digits = tuple(int(ch) for ch in iin)
    century_digit = digits[6]
    if century_digit not in (1, 2, 3, 4, 5, 6):
        frappe.throw("Invalid 7th digit in IIN (century/gender indicator).")

    century_map = {1: 1800, 2: 1800, 3: 1900, 4: 1900, 5: 2000, 6: 2000}
    year = century_map[century_digit] + int(iin[0:2])
    month = int(iin[2:4])
    day = int(iin[4:6])

    try:
        dob = datetime.date(year, month, day)
    except ValueError:
        frappe.throw("Invalid birth date encoded in the first 6 digits of IIN.")

    w1 = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
    w2 = (3, 4, 5, 6, 7, 8, 9, 10, 11, 1, 2)

    control = sum(d * w for d, w in zip(digits[:11], w1)) % 11
    if control == 10:
        control = sum(d * w for d, w in zip(digits[:11], w2)) % 11

    if control == 10 or control != digits[11]:
        frappe.throw("Invalid IIN checksum (12th digit does not match).")

    if not doc.dob:
        doc.dob = dob
    if not doc.sex:
        gender_name = "Male" if century_digit in (1, 3, 5) else "Female"
        if frappe.db.exists("Gender", gender_name):
            doc.sex = gender_name
