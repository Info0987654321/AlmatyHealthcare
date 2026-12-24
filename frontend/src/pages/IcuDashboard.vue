<template>
  <div style="display: flex; flex-direction: column; height: 100%; overflow: hidden;">
    <header style="background-color: #ffffff; padding: 12px 20px; border-bottom: 1px solid #e2e8f0; display: flex; justify-content: space-between; align-items: center;">
      <div style="display: flex; align-items: center; gap: 16px;">
        <h1 style="font-size: 16px; font-weight: 700; color: #0f172a; margin: 0;">{{ __('ICU Station Monitor') }}</h1>
        <span style="background-color: #eff6ff; color: #1d4ed8; padding: 3px 10px; border-radius: 12px; font-size: 12px; font-weight: 600;">
          {{ __('Occupied beds') }}: {{ occupiedCount }} / {{ beds.length }}
        </span>
      </div>

      <div style="display: flex; align-items: center; gap: 10px;">
        <label style="font-size: 12px; color: #475569; display: flex; align-items: center; gap: 6px; cursor: pointer;">
          <input type="checkbox" v-model="onlyOccupied" />
          {{ __('Active beds only') }}
        </label>
        <a
          href="/desk/icu-intensive-care-sheet/new"
          style="background-color: #0f172a; color: #ffffff; padding: 6px 12px; border-radius: 6px; font-size: 12px; font-weight: 600; text-decoration: none;"
        >
          + {{ __('New ICU Sheet') }}
        </a>
        <button
          @click="loadBeds"
          style="background-color: #f1f5f9; color: #0f172a; padding: 6px 12px; border-radius: 6px; font-size: 12px; font-weight: 600; border: 1px solid #cbd5e1; cursor: pointer;"
        >
          {{ __('Refresh') }}
        </button>
      </div>
    </header>

    <div style="flex: 1; overflow-y: auto; padding: 16px 20px;">
            <div v-if="tab === 'anes'" style="background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden;">
        <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 13px;">
          <thead>
            <tr style="background-color: #f8fafc; border-bottom: 1px solid #e2e8f0; color: #475569; font-size: 11px; text-transform: uppercase;">
              <th style="padding: 10px 14px;">Record ID</th>
              <th style="padding: 10px 14px;">{{ __('Patient Name') }}</th>
              <th style="padding: 10px 14px;">Date</th>
              <th style="padding: 10px 14px;">Anesthesia Type</th>
              <th style="padding: 10px 14px;">ASA</th>
              <th style="padding: 10px 14px; text-align: right;">{{ __('Action') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="a in anesthList" :key="a.name" @click="router.push(`/anesthesia/${a.name}`)" style="border-bottom: 1px solid #f1f5f9; cursor: pointer;" class="bed-row">
              <td style="padding: 10px 14px; font-family: monospace; font-weight: 700;">{{ a.name }}</td>
              <td style="padding: 10px 14px; font-weight: 600;">{{ a.patient_name }}</td>
              <td style="padding: 10px 14px;">{{ a.anesthesia_date }}</td>
              <td style="padding: 10px 14px;">{{ a.anesthesia_type || "—" }}</td>
              <td style="padding: 10px 14px;">{{ a.asa_class || "—" }}</td>
              <td style="padding: 10px 14px; text-align: right;">
                <button style="background-color: #2563eb; color: #fff; border: none; padding: 5px 10px; border-radius: 5px; font-size: 12px; cursor: pointer;">Open 5-min →</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-else style="background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden;">
        <table style="width: 100%; border-collapse: collapse; text-align: left; font-size: 13px;">
          <thead>
            <tr style="background-color: #f8fafc; border-bottom: 1px solid #e2e8f0; color: #475569; font-size: 11px; text-transform: uppercase;">
              <th style="padding: 10px 14px; width: 140px;">{{ __('Bed / Ward') }}</th>
              <th style="padding: 10px 14px; width: 110px;">{{ __('Status') }}</th>
              <th style="padding: 10px 14px;">{{ __('Patient Name') }}</th>
              <th style="padding: 10px 14px; width: 140px;">{{ __('ICU Sheet') }}</th>
              <th style="padding: 10px 14px; width: 90px;">{{ __('Respiration') }}</th>
              <th style="padding: 10px 14px; width: 80px; text-align: center;">HR</th>
              <th style="padding: 10px 14px; width: 95px; text-align: center;">BP</th>
              <th style="padding: 10px 14px; width: 80px; text-align: center;">SpO2</th>
              <th style="padding: 10px 14px; width: 110px; text-align: right;">{{ __('Action') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="bed in filteredBeds"
              :key="bed.name"
              @click="openPatientMonitor(bed)"
              :style="{
                borderBottom: '1px solid #f1f5f9',
                cursor: bed.status === 'Occupied' ? 'pointer' : 'default',
                backgroundColor: bed.has_alarm ? '#fef2f2' : (bed.status === 'Occupied' ? '#ffffff' : '#fafafa')
              }"
              class="bed-row"
            >
              <td style="padding: 10px 14px; font-weight: 700; color: #0f172a;">
                {{ bed.bed_number }}
              </td>
              <td style="padding: 10px 14px;">
                <span v-if="bed.has_alarm" style="background-color: #dc2626; color: #fff; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 700;">
                  ALARM
                </span>
                <span v-else-if="bed.status === 'Occupied'" style="background-color: #dcfce7; color: #166534; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">
                  Occupied
                </span>
                <span v-else style="color: #94a3b8; font-size: 12px;">
                  Available
                </span>
              </td>
              <td style="padding: 10px 14px; font-weight: 600; color: #1e293b;">
                {{ bed.patient_name || '—' }}
              </td>
              <td style="padding: 10px 14px; font-family: monospace; font-size: 12px; color: #475569;">
                {{ bed.current_flowsheet || '—' }}
              </td>
              <td style="padding: 10px 14px;">
                <span v-if="bed.is_ventilated" style="background-color: #dbeafe; color: #1e40af; padding: 2px 7px; border-radius: 4px; font-size: 11px; font-weight: 700;">
                  MV
                </span>
                <span v-else-if="bed.status === 'Occupied'" style="color: #64748b; font-size: 12px;">{{ __('Spont.') }}</span>
                <span v-else style="color: #cbd5e1;">—</span>
              </td>
              <td style="padding: 10px 14px; text-align: center; font-family: monospace; font-weight: 700; color: #e11d48;">
                {{ bed.vitals.HR ?? '—' }}
              </td>
              <td style="padding: 10px 14px; text-align: center; font-family: monospace; font-weight: 700; color: #2563eb;">
                {{ bed.vitals.SBP ? `${bed.vitals.SBP}/${bed.vitals.DBP || '?'}` : '—' }}
              </td>
              <td :style="{ padding: '10px 14px', textAlign: 'center', fontFamily: 'monospace', fontWeight: '700', color: (bed.vitals.SPO2 && bed.vitals.SPO2 < 90) ? '#dc2626' : '#059669' }">
                {{ bed.vitals.SPO2 ? `${bed.vitals.SPO2}%` : '—' }}
              </td>
              <td style="padding: 10px 14px; text-align: right;">
                <button
                  v-if="bed.status === 'Occupied' && bed.current_flowsheet"
                  style="background-color: #2563eb; color: #ffffff; border: none; padding: 5px 10px; border-radius: 5px; font-size: 12px; font-weight: 600; cursor: pointer;"
                >
                  {{ __('Open') }} →
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
const call = (m, a) => window.frappe.xcall(m, a)
const __ = (t) => (window.__ ? window.__(t) : t)

const router = useRouter()
const beds = ref([])
const anesthList = ref([])
const tab = ref('icu')
const onlyOccupied = ref(true)

const occupiedCount = computed(() => beds.value.filter(b => b.status === 'Occupied').length)
const filteredBeds = computed(() => onlyOccupied.value ? beds.value.filter(b => b.status === 'Occupied') : beds.value)

const loadBeds = async () => {
  beds.value = await call('almatyhealthcare.api.dashboard.get_icu_beds_status')
  anesthList.value = await call('almatyhealthcare.api.anesthesia.get_anesthesia_list')
}

const openPatientMonitor = (bed) => {
  if (bed.status === 'Occupied' && bed.current_flowsheet) {
    router.push(`/monitor/${bed.current_flowsheet}`)
  }
}

onMounted(loadBeds)
</script>

<style>
.bed-row:hover {
  background-color: #f1f5f9 !important;
}
</style>
