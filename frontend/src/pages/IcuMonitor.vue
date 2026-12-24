<template>
  <div class="p-3 bg-slate-50 h-screen flex flex-col gap-3">
    <div class="flex justify-between items-center bg-white px-3 py-2 rounded border shadow-sm">
      <div class="flex items-center gap-3">
        <button @click="$router.push('/')" class="px-2.5 py-1 bg-slate-100 hover:bg-slate-200 rounded text-xs font-semibold">
          ← {{ __('All Beds') }}
        </button>
        <div>
          <span class="font-bold text-sm text-slate-800">{{ patientName }}</span>
          <span class="ml-2 text-xs text-slate-500">{{ __('Sheet') }}: {{ route.params.flowsheetName }} ({{ sheetDate }})</span>
        </div>
      </div>
      <div class="text-xs font-semibold text-blue-700 bg-blue-50 px-3 py-1 rounded">
        {{ __('Fluid Balance') }}: {{ waterBalance > 0 ? `+${waterBalance}` : waterBalance }} ml
      </div>
    </div>

    <div class="bg-white p-2 rounded border shadow-sm h-60">
      <v-chart class="w-full h-full" :option="chartOption" autoresize />
    </div>

    <div class="bg-white rounded border shadow-sm flex-1 overflow-hidden">
      <ag-grid-vue
        class="ag-theme-alpine w-full h-full"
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
const patientName = ref('')
const sheetDate = ref('')

const hours = [
  '08:00', '09:00', '10:00', '11:00', '12:00', '13:00', '14:00', '15:00',
  '16:00', '17:00', '18:00', '19:00', '20:00', '21:00', '22:00', '23:00',
  '00:00', '01:00', '02:00', '03:00', '04:00', '05:00', '06:00', '07:00'
]

const rowData = ref([
  { code: 'HR', name: __('Heart Rate (bpm)'), isSum: false },
  { code: 'SBP', name: __('BP Systolic (mmHg)'), isSum: false },
  { code: 'DBP', name: __('BP Diastolic (mmHg)'), isSum: false },
  { code: 'SPO2', name: __('SpO2 (%)'), isSum: false },
  { code: 'TEMP', name: __('Temperature (°C)'), isSum: false },
  { code: 'VENT_MODE', name: __('Ventilation Mode'), isSum: false },
  { code: 'INFUSION', name: __('Intake (ml)'), isSum: true },
  { code: 'DIURESIS', name: __('Output (ml)'), isSum: true },
  { code: 'NOTES', name: __('Nursing Notes'), isSum: false },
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
  { field: 'name', headerName: __('Parameter'), pinned: 'left', width: 185, editable: false, cellClass: params => params.data.isMed ? 'font-semibold bg-emerald-50 text-emerald-900 text-xs' : 'font-semibold bg-slate-100 text-xs' },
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
  const res = await call('almatyhealthcare.api.flowsheet.get_flowsheet_matrix', {
    flowsheet_name: route.params.flowsheetName
  })
  patientName.value = res.patient_name
  sheetDate.value = res.date

  res.rows.forEach(item => {
    const h = item.hour_time
    if (!hours.includes(h)) return
    rowData.value.forEach(r => {
      if (item[r.code] !== null && item[r.code] !== undefined) {
        r[h] = item[r.code]
      }
    })
  })
  const meds = await call('almatyhealthcare.api.flowsheet.get_medications_for_sheet', { flowsheet_name: route.params.flowsheetName })
  meds.forEach(m => {
    const medRow = { code: `MED_${m.row_name}`, rowName: m.row_name, name: m.label, isSum: false, isMed: true }
    Object.assign(medRow, m.marks)
    rowData.value.push(medRow)
  })
})

const onCellValueChanged = async (event) => {
  const hour = event.colDef.field
  if (!hours.includes(hour)) return
  if (event.data.isMed) {
    await call('almatyhealthcare.api.flowsheet.upsert_medication_mark', {
      row_name: event.data.rowName,
      hour_str: hour,
      value: event.newValue
    })
    return
  }
  await call('almatyhealthcare.api.flowsheet.upsert_cell_value', {
    flowsheet_name: route.params.flowsheetName,
    hour_str: hour,
    parameter_code: event.data.code,
    value: event.newValue
  })
}
</script>
