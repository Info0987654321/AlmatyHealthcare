import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

SURGERY_DOCTYPES = (
    "Operation Protocol",
    "Anesthesia Record",
    "Pretransfusion Epicrisis",
    "Transfusion Protocol",
)

def create_doctype_if_missing(name, module, autoname, fields, istable=0):
    if frappe.db.exists("DocType", name):
        return
    perms = []
    if not istable:
        for role in ["System Manager", "Healthcare Administrator", "Healthcare Practitioner", "Physician"]:
            if frappe.db.exists("Role", role):
                perms.append({
                    "role": role,
                    "read": 1,
                    "write": 1,
                    "create": 1,
                    "submit": 1,
                    "cancel": 1 if role in ("System Manager", "Healthcare Administrator") else 0,
                })
    frappe.get_doc({
        "doctype": "DocType",
        "name": name,
        "module": module,
        "custom": 1,
        "istable": istable,
        "is_submittable": 0 if istable else 1,
        "autoname": autoname,
        "fields": fields,
        "permissions": perms,
    }).insert(ignore_permissions=True)

def setup_all():
    module = "Almaty Surgery" if frappe.db.exists("Module Def", "Almaty Surgery") else "Healthcare"

    create_doctype_if_missing("Anesthesia Monitoring Item", module, "hash", [
        {"fieldname": "time_point", "label": "Время", "fieldtype": "Data", "in_list_view": 1, "reqd": 1},
        {"fieldname": "bp", "label": "АД (мм рт.ст.)", "fieldtype": "Data", "in_list_view": 1},
        {"fieldname": "pulse", "label": "ЧСС (уд/мин)", "fieldtype": "Int", "in_list_view": 1},
        {"fieldname": "spo2", "label": "SpO2 (%)", "fieldtype": "Int", "in_list_view": 1},
        {"fieldname": "drugs_given", "label": "Препараты и доза", "fieldtype": "Data", "in_list_view": 1},
    ], istable=1)

    create_doctype_if_missing("Operation Protocol", module, "OP-.YYYY.-.#####", [
        {"fieldname": "patient", "label": "Пациент", "fieldtype": "Link", "options": "Patient", "reqd": 1, "in_list_view": 1},
        {"fieldname": "inpatient_record", "label": "Карта стационара", "fieldtype": "Link", "options": "Inpatient Record"},
        {"fieldname": "operation_date", "label": "Дата и время начала", "fieldtype": "Datetime", "reqd": 1, "in_list_view": 1},
        {"fieldname": "end_time", "label": "Время окончания", "fieldtype": "Datetime"},
        {"fieldname": "col_1", "fieldtype": "Column Break"},
        {"fieldname": "surgeon", "label": "Оперирующий хирург", "fieldtype": "Link", "options": "Healthcare Practitioner", "reqd": 1, "in_list_view": 1},
        {"fieldname": "assistants", "label": "Ассистенты", "fieldtype": "Data"},
        {"fieldname": "anesthesiologist", "label": "Анестезиолог", "fieldtype": "Link", "options": "Healthcare Practitioner"},
        {"fieldname": "scrub_nurse", "label": "Операционная медсестра", "fieldtype": "Data"},
        {"fieldname": "sec_diag", "label": "Диагнозы и название операции", "fieldtype": "Section Break"},
        {"fieldname": "preop_diagnosis", "label": "Предоперационный диагноз (МКБ-10)", "fieldtype": "Small Text", "reqd": 1},
        {"fieldname": "operation_name", "label": "Название операции", "fieldtype": "Data", "reqd": 1},
        {"fieldname": "postop_diagnosis", "label": "Послеоперационный диагноз", "fieldtype": "Small Text", "reqd": 1},
        {"fieldname": "sec_course", "label": "Описание хода операции", "fieldtype": "Section Break"},
        {"fieldname": "operation_course", "label": "Ход операции", "fieldtype": "Text Editor", "reqd": 1},
        {"fieldname": "blood_loss_ml", "label": "Кровопотеря (мл)", "fieldtype": "Int"},
        {"fieldname": "drainage", "label": "Дренажи и тампоны", "fieldtype": "Small Text"},
        {"fieldname": "histology", "label": "Материал на гистологию", "fieldtype": "Small Text"},
    ])
    create_doctype_if_missing("Anesthesia Record", module, "AN-.YYYY.-.#####", [
        {"fieldname": "patient", "label": "Пациент", "fieldtype": "Link", "options": "Patient", "reqd": 1, "in_list_view": 1},
        {"fieldname": "inpatient_record", "label": "Карта стационара", "fieldtype": "Link", "options": "Inpatient Record"},
        {"fieldname": "anesthesia_date", "label": "Дата анестезии", "fieldtype": "Date", "reqd": 1, "in_list_view": 1},
        {"fieldname": "col_1", "fieldtype": "Column Break"},
        {"fieldname": "anesthesiologist", "label": "Анестезиолог-реаниматолог", "fieldtype": "Link", "options": "Healthcare Practitioner", "reqd": 1, "in_list_view": 1},
        {"fieldname": "anesthetist_nurse", "label": "Медсестра-анестезист", "fieldtype": "Data"},
        {"fieldname": "asa_class", "label": "Риск по шкале ASA", "fieldtype": "Select", "options": "ASA I\nASA II\nASA III\nASA IV\nASA V\nASA E", "reqd": 1},
        {"fieldname": "anesthesia_type", "label": "Вид анестезии", "fieldtype": "Select", "options": "Общая (ЭТН)\nТотальная в/в (ТВА)\nСпинальная\nЭпидуральная\nПроводниковая\nМестная", "reqd": 1},
        {"fieldname": "sec_prep", "label": "Премедикация и индукция", "fieldtype": "Section Break"},
        {"fieldname": "premedication", "label": "Премедикация", "fieldtype": "Small Text"},
        {"fieldname": "airway_management", "label": "Обеспечение проходимости ДП", "fieldtype": "Small Text"},
        {"fieldname": "sec_mon", "label": "Наркозная карта (Мониторинг)", "fieldtype": "Section Break"},
        {"fieldname": "monitoring_table", "label": "Этапы анестезии", "fieldtype": "Table", "options": "Anesthesia Monitoring Item"},
        {"fieldname": "sec_out", "label": "Течение и выход из анестезии", "fieldtype": "Section Break"},
        {"fieldname": "infusion_total", "label": "Объем инфузии / диурез", "fieldtype": "Small Text"},
        {"fieldname": "anesthesia_protocol", "label": "Протокол анестезии и выход", "fieldtype": "Text Editor", "reqd": 1},
    ])

    create_doctype_if_missing("Pretransfusion Epicrisis", module, "PTE-.YYYY.-.#####", [
        {"fieldname": "patient", "label": "Пациент", "fieldtype": "Link", "options": "Patient", "reqd": 1, "in_list_view": 1},
        {"fieldname": "inpatient_record", "label": "Карта стационара", "fieldtype": "Link", "options": "Inpatient Record"},
        {"fieldname": "epicrisis_date", "label": "Дата и время", "fieldtype": "Datetime", "reqd": 1, "in_list_view": 1},
        {"fieldname": "practitioner", "label": "Лечащий врач", "fieldtype": "Link", "options": "Healthcare Practitioner", "reqd": 1},
        {"fieldname": "col_1", "fieldtype": "Column Break"},
        {"fieldname": "blood_group", "label": "Группа крови реципиента", "fieldtype": "Select", "options": "O (I)\nA (II)\nB (III)\nAB (IV)", "reqd": 1},
        {"fieldname": "rh_factor", "label": "Резус-фактор (Rh)", "fieldtype": "Select", "options": "Rh+\nRh-", "reqd": 1},
        {"fieldname": "phenotype", "label": "Фенотип / Антитела", "fieldtype": "Data"},
        {"fieldname": "sec_ind", "label": "Обоснование трансфузии", "fieldtype": "Section Break"},
        {"fieldname": "lab_values", "label": "Показатели крови (Hb, Ht, Тромбоциты)", "fieldtype": "Small Text", "reqd": 1},
        {"fieldname": "indications", "label": "Показания и отсутствие альтернатив", "fieldtype": "Text Editor", "reqd": 1},
        {"fieldname": "planned_component", "label": "Компонент крови и объем (мл)", "fieldtype": "Data", "reqd": 1},
    ])

    create_doctype_if_missing("Transfusion Protocol", module, "TP-.YYYY.-.#####", [
        {"fieldname": "patient", "label": "Пациент", "fieldtype": "Link", "options": "Patient", "reqd": 1, "in_list_view": 1},
        {"fieldname": "pretransfusion_epicrisis", "label": "Претрансфузионный эпикриз", "fieldtype": "Link", "options": "Pretransfusion Epicrisis"},
        {"fieldname": "transfusion_date", "label": "Начало трансфузии", "fieldtype": "Datetime", "reqd": 1, "in_list_view": 1},
        {"fieldname": "practitioner", "label": "Врач-трансфузиолог", "fieldtype": "Link", "options": "Healthcare Practitioner", "reqd": 1},
        {"fieldname": "col_1", "fieldtype": "Column Break"},
        {"fieldname": "component_name", "label": "Компонент крови", "fieldtype": "Data", "reqd": 1},
        {"fieldname": "container_number", "label": "№ контейнера / Код донации", "fieldtype": "Data", "reqd": 1},
        {"fieldname": "blood_center", "label": "Центр крови и срок годности", "fieldtype": "Data", "reqd": 1},
        {"fieldname": "volume_ml", "label": "Объем (мл)", "fieldtype": "Int", "reqd": 1},
        {"fieldname": "sec_tests", "label": "Пробы на совместимость", "fieldtype": "Section Break"},
        {"fieldname": "recipient_control_group", "label": "Контроль группы реципиента", "fieldtype": "Data", "reqd": 1},
        {"fieldname": "donor_control_group", "label": "Контроль группы донора", "fieldtype": "Data", "reqd": 1},
        {"fieldname": "compatibility_tests", "label": "Индивидуальная совместимость", "fieldtype": "Small Text", "reqd": 1},
        {"fieldname": "biological_test", "label": "Биологическая проба", "fieldtype": "Select", "options": "Совместима (реакций нет)\nНесовместима", "reqd": 1},
        {"fieldname": "sec_obs", "label": "Наблюдение (15 / 30 / 60 мин)", "fieldtype": "Section Break"},
        {"fieldname": "post_observation", "label": "Динамика АД, ЧСС, Т° и диуреза", "fieldtype": "Text Editor", "reqd": 1},
        {"fieldname": "complications", "label": "Осложнения", "fieldtype": "Data", "default": "Осложнений не наблюдалось"},
    ])

    eds_fields = {}
    for dt in SURGERY_DOCTYPES:
        eds_fields[dt] = [
            {"fieldname": "eds_section", "label": "Электронная цифровая подпись (НУЦ РК)", "fieldtype": "Section Break", "collapsible": 1},
            {"fieldname": "eds_signed", "label": "Подписано ЭЦП", "fieldtype": "Check", "read_only": 1, "no_copy": 1},
            {"fieldname": "eds_signed_by", "label": "Кем и когда подписано", "fieldtype": "Data", "read_only": 1, "no_copy": 1},
            {"fieldname": "eds_signature", "label": "Подпись CAdES (CMS)", "fieldtype": "Long Text", "read_only": 1, "no_copy": 1},
        ]
    create_custom_fields(eds_fields, update=True)
    frappe.db.commit()
    print("4 хирургических и трансфузиологических протокола РК созданы!")
