<template>
  <div style="padding: 12px 16px; background-color: #f8fafc; height: 100%; display: flex; flex-direction: column; gap: 10px;">
    <div style="display: flex; justify-content: space-between; align-items: center; background-color: #ffffff; padding: 8px 14px; border-radius: 6px; border: 1px solid #e2e8f0;">
      <div style="display: flex; align-items: center; gap: 12px;">
        <button @click="$router.push('/')" style="padding: 5px 10px; background-color: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 5px; font-size: 12px; font-weight: 600; cursor: pointer;">
          ← Back
        </button>
        <div>
          <span style="font-weight: 700; font-size: 14px; color: #0f172a;">{{ info.patient_name }}</span>
          <span style="margin-left: 10px; font-size: 12px; color: #64748b;">{{ __('Anesthesia') }}: {{ route.params.recordName }} ({{ info.date }})</span>
        </div>
      </div>
      <div style="display: flex; align-items: center; gap: 10px;">
        <span v-if="info.asa_class" style="background-color: #fef3c7; color: #92400e; padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: 700;">{{ info.asa_class }}</span>
        <span v-if="info.anesthesia_type" style="background-color: #eff6ff; color: #1d4ed8; padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">{{ info.anesthesia_type }}</span>
        <a :href="`/desk/anesthesia-record/${route.params.recordName}`" style="font-size: 12px; color: #475569; text-decoration: underline;">{{ __('Open Form') }}</a>
      </div>
    </div>

    <div style="background-color: #ffffff; padding: 8px; border-radius: 6px; border: 1px solid #e2e8f0; height: 220px;">
      <v-chart style="width: 100%; height: 100%;" :option="chartOption" autoresize />
    </div>

    <div style="background-color: #ffffff; border-radius: 6px; border: 1px solid #e2e8f0; flex: 1; overflow: hidden;">
      <ag-grid-vue
        class="ag-theme-alpine"
        style="width: 100%; height: 100%;"
        :rowData="rowData"
        :columnDefs="columnDefs"
        :defaultColDef="defaultColDef"
        :stopEditingWhenCellsLoseFocus="true"
        @cell-value-changed="onCellValueChanged"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { AgGridVue } from 'ag-grid-vue3'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
const call = (m, a) => window.frappe.xcall(m, a)
const __ = (t) => (window.__ ? window.__(t) : t)

use([LineChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer])

const route = useRoute()
const info = ref({ patient_name: '', date: '', anesthesia_type: '', asa_class: '' })
const sheetDate = ref('')

const hours = Array.from({ length: 192 }, (_, i) => `${String(8 + Math.floor(i*5/60)).padStart(2,"0")}:${String(i*5%60).padStart(2,"0")}`); const _old = [
  '08:00', '09:00', '10:00', '11:00', '12:00', '13:00', '14:00', '15:00',
  '16:00', '17:00', '18:00', '19:00', '20:00', '21:00', '22:00', '23:00',
  '00:00', '01:00', '02:00', '03:00', '04:00', '05:00', '06:00', '07:00'
]

const rowData = ref([
  { code: "HR", name: __('Heart Rate (bpm)') },
  { code: "SBP", name: __('BP Systolic (mmHg)') },
  { code: "DBP", name: __('BP Diastolic (mmHg)') },
  { code: "SPO2", name: __('SpO2 (%)') },
  { code: "DRUGS", name: __('Drugs / Events') },
])
const waterBalance = computed(() => {
  const inf = rowData.value.find(r => r.code === 'INFUSION') || {}
  const diur = rowData.value.find(r => r.code === 'DIURESIS') || {}
  const sumIn = hours.reduce((acc, h) => acc + (Number(inf[h]) || 0), 0)
  const sumOut = hours.reduce((acc, h) => acc + (Number(diur[h]) || 0), 0)
  return sumIn - sumOut
})

const defaultColDef = {
  editable: true,
  resizable: true,
  width: 68,
  cellClass: 'text-center font-mono text-xs'
}

const columnDefs = computed(() => [
  { field: 'name', headerName: __('Parameter'), pinned: 'left', width: 185, editable: false, cellClass: 'font-semibold bg-slate-100 text-xs' },
  ...hours.map(h => ({
    field: h,
    headerName: h,
    cellStyle: params => {
      const val = Number(params.value)
      if (!val) return null
      if (params.data.code === 'SPO2' && val < 90) return { backgroundColor: '#fee2e2', color: '#b91c1c', fontWeight: 'bold' }
      if (params.data.code === 'HR' && (val > 120 || val < 50)) return { backgroundColor: '#fef3c7', color: '#b45309' }
      return null
    }
  })),
  {
    headerName: __('Total'),
    pinned: 'right',
    width: 85,
    editable: false,
    cellClass: 'font-bold bg-blue-50 text-right',
    valueGetter: params => params.data.isSum ? hours.reduce((acc, h) => acc + (Number(params.data[h]) || 0), 0) : '—'
  }
])

const chartOption = computed(() => {
  const getSeries = (code) => {
    const row = rowData.value.find(r => r.code === code)
    return hours.map(h => (row && row[h] !== undefined && row[h] !== '' ? Number(row[h]) : null))
  }
  return {
    tooltip: { trigger: 'axis' },
    legend: { data: ['HR', 'BP Sys', 'BP Dia', 'SpO2'], top: 0 },
    grid: { left: 45, right: 20, top: 30, bottom: 25 },
    xAxis: { type: 'category', data: hours },
    yAxis: { type: 'value', min: 40, max: 200 },
    series: [
      { name: 'HR', type: 'line', data: getSeries('HR'), smooth: true, itemStyle: { color: '#ef4444' }, connectNulls: true },
      { name: 'BP Sys', type: 'line', data: getSeries('SBP'), itemStyle: { color: '#2563eb' }, connectNulls: true },
      { name: 'BP Dia', type: 'line', data: getSeries('DBP'), itemStyle: { color: '#60a5fa' }, connectNulls: true },
      { name: 'SpO2', type: 'line', data: getSeries('SPO2'), smooth: true, itemStyle: { color: '#10b981' }, connectNulls: true }
    ]
  }
})

onMounted(async () => {
  const res = await call('almatyhealthcare.api.anesthesia.get_anesthesia_matrix', {
    record_name: route.params.recordName
  })
  info.value = res
  sheetDate.value = res.date

  res.rows.forEach(item => {
    const h = item.time_point
    if (!hours.includes(h)) return
    rowData.value.forEach(r => {
      if (item[r.code] !== null && item[r.code] !== undefined) {
        r[h] = item[r.code]
      }
    })
  })
})

const onCellValueChanged = async (event) => {
  const hour = event.colDef.field
  if (!hours.includes(hour)) return
  await call('almatyhealthcare.api.anesthesia.upsert_anesthesia_cell', {
    record_name: route.params.recordName,
    time_str: hour,
    parameter_code: event.data.code,
    value: event.newValue
  })
}
</script>
