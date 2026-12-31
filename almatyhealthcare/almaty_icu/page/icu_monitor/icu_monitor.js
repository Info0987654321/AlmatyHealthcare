// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
// For license information, please see license.txt

frappe.pages['icu-monitor'].on_page_load = function(wrapper) {
	let page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'ICU Station Monitor',
		single_column: true
	});

	// Убираем лишние отступы стандартной страницы, чтобы таблица и графики заняли 100% ширины
	$(wrapper).find('.layout-main-section').css({'padding': '0', 'border': 'none'});
	$(wrapper).find('.page-head').hide();

	// Вставляем контейнер для нашего Vue-приложения
	$(wrapper).find('.layout-main-section').html('<div id="icu-desk-app" style="height: calc(100vh - 50px); overflow: hidden;"></div>');

	// Подключаем собранные бандлы вашего Vue-приложения
	let asset_base = '/assets/almatyhealthcare/frontend/assets/';
	fetch('/almatyhealthcare')
		.then(r => r.text())
		.then(html => {
			let doc = new DOMParser().parseFromString(html, 'text/html');
			doc.querySelectorAll('link[rel="stylesheet"]').forEach(link => {
				frappe.require(link.getAttribute('href'));
			});
			doc.querySelectorAll('script[type="module"]').forEach(script => {
				let s = document.createElement('script');
				s.type = 'module';
				s.src = script.getAttribute('src');
				document.body.appendChild(s);
			});
		});
};
