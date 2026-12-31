// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026, Almaty Healthcare (https://healthcare.almaty.one)
// For license information, please see license.txt

import AnesthesiaMonitor from './pages/AnesthesiaMonitor.vue'
import { createRouter, createWebHashHistory } from 'vue-router'
import IcuDashboard from './pages/IcuDashboard.vue'
import IcuMonitor from './pages/IcuMonitor.vue'

const routes = [
  { path: '/', name: 'Dashboard', component: IcuDashboard },
  { path: '/monitor/:flowsheetName', name: 'Monitor', component: IcuMonitor },
  { path: '/anesthesia/:recordName', name: 'Anesthesia', component: AnesthesiaMonitor },
  { path: '/:pathMatch(.*)*', component: IcuDashboard },
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
})

export { router }
export default router
