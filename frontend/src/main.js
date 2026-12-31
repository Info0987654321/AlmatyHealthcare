// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
// For license information, please see license.txt

import './style.css'
import 'ag-grid-community/styles/ag-grid.css'
import 'ag-grid-community/styles/ag-theme-alpine.css'
import { createApp } from 'vue'
import router from './router'
import App from './App.vue'
import { frappeRequest, setConfig } from 'frappe-ui'

setConfig('resourceFetcher', frappeRequest)

const mountTarget = document.getElementById('icu-desk-app') ? '#icu-desk-app' : '#app'
const app = createApp(App)
app.use(router)
app.mount(mountTarget)
