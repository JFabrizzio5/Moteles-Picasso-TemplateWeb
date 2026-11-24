<script setup>
// Reportes en dos pestañas (Operación y Finanzas), cada una con su submenú para
// ver un reporte a la vez. La sucursal es la de «Estás viendo», arriba.
// Indicadores con su definición: cumplimiento, conformidad, tiempo de solución
// y reincidencia. Sin revisar nunca se presenta como aprobado.
import { computed, onActivated, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { mdiCashMultiple, mdiClipboardCheckOutline } from '@mdi/js'

import BotonPdf from '@/components/BotonPdf.vue'
import Esqueleto from '@/components/Esqueleto.vue'
import Pestanas from '@/components/Pestanas.vue'
import ReporteFinanzas from '@/components/ReporteFinanzas.vue'
import Segmento from '@/components/Segmento.vue'
import { useToast } from '@/composables/useToast.js'
import { corto, hoyISO, mensajeError, porcentaje } from '@/lib/formato.js'
import * as picasso from '@/services/picasso.js'
import { usePerfilStore } from '@/stores/perfil.store.js'

const avisos = useToast()
const perfil = usePerfilStore()
const ruta = useRoute()
const router = useRouter()
const datos = ref(null)
const dias = ref(6)
const cargando = ref(true)
const PERIODOS = [
  { valor: 0, texto: 'Hoy' },
  { valor: 6, texto: '7 días' },
  { valor: 29, texto: '30 días' },
  { valor: 89, texto: '90 días' },
]

// -- pestañas y submenús (en la dirección, para volver al mismo reporte) ---------
const PESTANAS = [
  { valor: 'operacion', texto: 'Operación', icono: mdiClipboardCheckOutline },
  { valor: 'finanzas', texto: 'Finanzas', icono: mdiCashMultiple },
]
const unaSucursal = computed(() => Boolean(perfil.sucursalVista) || !perfil.veTodas)
const SUBMENUS = computed(() => ({
  operacion: [
    { valor: 'resumen', texto: 'Resumen' },
    ...(unaSucursal.value ? [] : [{ valor: 'sucursales', texto: 'Por sucursal' }]),
    { valor: 'fallas', texto: 'Fallas frecuentes' },
    { valor: 'reincidencias', texto: 'Reincidencias' },
  ],
  finanzas: [
    { valor: 'tiempo', texto: 'En el tiempo' },
    ...(unaSucursal.value ? [] : [{ valor: 'sucursales', texto: 'Por sucursal' }]),
    { valor: 'categorias', texto: 'Gastos por categoría' },
    { valor: 'pdf', texto: 'PDF' },
  ],
}))
const pestana = computed({
  get: () => (PESTANAS.some((p) => p.valor === ruta.query.tab) ? ruta.query.tab : 'operacion'),
  set: (v) => router.replace({ query: { ...ruta.query, tab: v, ver: undefined } }),
})
const ver = computed({
  get: () => {
    const opciones = SUBMENUS.value[pestana.value]
    return opciones.some((o) => o.valor === ruta.query.ver) ? ruta.query.ver : opciones[0].valor
  },
  set: (v) => router.replace({ query: { ...ruta.query, ver: v } }),
})

async function cargar(opc) {
  if (!opc?.silencioso) cargando.value = true
  try {
    datos.value = await picasso.indicadores({
      desde: hoyISO(dias.value),
      hasta: hoyISO(),
      sucursal_id: perfil.filtroSucursal || undefined,
    })
  } catch (e) {
    avisos.error(mensajeError(e))
  } finally {
    cargando.value = false
  }
}
watch(dias, cargar)
watch(() => perfil.filtroSucursal, () => cargar({ silencioso: true }))
onMounted(cargar)
let primera = true
onActivated(() => (primera ? (primera = false) : cargar({ silencioso: true })))

const horas = (h) => (h === null || h === undefined ? '—' : h < 48 ? `${h} h` : `${Math.round(h / 24)} días`)
const deQuien = computed(() =>
  perfil.veTodas ? (perfil.sucursalVista ? corto(perfil.sucursalVista.nombre) : 'Todas las sucursales') : corto(perfil.miSucursal?.nombre),
)
</script>

<template>
  <div class="contenedor pt-8">
    <p class="etiqueta etiqueta-vino mb-3">Reportes · {{ deQuien }}</p>
    <h1 class="titulo-pagina">Información que lleva <em>a una decisión.</em></h1>

    <div class="mt-5 flex flex-wrap items-center justify-between gap-3">
      <div class="sin-scroll -mx-4 flex gap-2 overflow-x-auto px-4 sm:mx-0 sm:px-0">
        <button v-for="p in PERIODOS" :key="p.valor" class="chip" :aria-pressed="dias === p.valor" @click="dias = p.valor">{{ p.texto }}</button>
      </div>
      <BotonPdf
        v-if="pestana === 'operacion'"
        :ruta="`/reportes/grupo.pdf?desde=${hoyISO(dias)}&hasta=${hoyISO()}`"
        :nombre="`Reporte-Picasso-${hoyISO(dias)}-a-${hoyISO()}.pdf`"
        texto="Reporte de operación (PDF)"
      />
    </div>

    <Pestanas v-if="perfil.perfil && !perfil.esAma" v-model="pestana" class="mt-7" :opciones="PESTANAS" />
    <Segmento v-model="ver" class="mt-4" :opciones="SUBMENUS[pestana]" />

    <!-- OPERACIÓN -->
    <template v-if="pestana === 'operacion'">
      <Esqueleto v-if="cargando && !datos" tipo="graficas" />
      <div v-else-if="datos" class="mt-5 transition-opacity" :class="cargando ? 'opacity-60' : ''">
        <!-- Resumen -->
        <div v-if="ver === 'resumen'" class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div class="tarjeta p-5">
            <p class="etiqueta">Cumplimiento de revisión</p>
            <p class="serif mt-2 text-[44px] leading-none">{{ porcentaje(datos.total.cumplimiento_gerente) }}</p>
            <p class="text-sm text-[var(--texto-2)]">gerente · ama {{ porcentaje(datos.total.cumplimiento_ama) }}</p>
            <p class="mt-3 text-[12px] text-[var(--texto-3)]">Completas / exigibles, por puesto y frecuencia.</p>
          </div>
          <div class="tarjeta p-5">
            <p class="etiqueta">Conformidad de puntos</p>
            <p class="serif mt-2 text-[44px] leading-none">{{ porcentaje(datos.total.conformidad) }}</p>
            <p class="text-sm text-[var(--texto-2)]">{{ datos.total.bien }} bien · {{ datos.total.fallas }} fallas</p>
            <p class="mt-3 text-[12px] text-[var(--texto-3)]">Bien / (Bien + Falla). No aplica: {{ datos.total.no_aplica }} · Sin revisar: {{ datos.total.sin_revisar }}.</p>
          </div>
          <div class="tarjeta p-5">
            <p class="etiqueta">Tiempo de solución</p>
            <p class="serif mt-2 text-[44px] leading-none">{{ horas(datos.total.horas_solucion_promedio) }}</p>
            <p class="text-sm text-[var(--texto-2)]">promedio · {{ datos.total.cerradas }} cerrados</p>
            <p class="mt-3 text-[12px] text-[var(--texto-3)]">El abierto más antiguo lleva {{ horas(datos.total.horas_abiertas_max) }}.</p>
          </div>
          <button class="tarjeta p-5 text-left" @click="ver = 'reincidencias'">
            <p class="etiqueta">Reincidencia</p>
            <p class="serif mt-2 text-[44px] leading-none">{{ datos.reincidencias.length }}</p>
            <p class="text-sm text-[var(--texto-2)]">cuartos con la misma falla repetida</p>
            <p class="mt-3 text-[12px] text-[var(--texto-3)]">Misma categoría, misma habitación, dentro del periodo.</p>
          </button>
        </div>

        <!-- Por sucursal: tabla en escritorio, tarjetas en el celular -->
        <template v-else-if="ver === 'sucursales'">
          <div class="tarjeta hidden overflow-hidden md:block">
            <table class="w-full text-left text-[14px]">
              <thead class="bg-[var(--carbon)] text-[#f5f7fa]">
                <tr>
                  <th class="etiqueta px-4 py-3 !text-[#f5f7fa]/80">Sucursal</th>
                  <th class="etiqueta px-4 py-3 !text-[#f5f7fa]/80">Gerente</th>
                  <th class="etiqueta px-4 py-3 !text-[#f5f7fa]/80">Ama</th>
                  <th class="etiqueta px-4 py-3 !text-[#f5f7fa]/80">Conformidad</th>
                  <th class="etiqueta px-4 py-3 !text-[#f5f7fa]/80">Fallas</th>
                  <th class="etiqueta px-4 py-3 !text-[#f5f7fa]/80">Abiertos</th>
                  <th class="etiqueta px-4 py-3 !text-[#f5f7fa]/80">Solución</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="(s, i) in datos.sucursales"
                  :key="s.sucursal_id"
                  class="cursor-pointer hover:bg-[var(--superficie-3)]"
                  :class="i % 2 ? '' : 'bg-[var(--superficie-2)]'"
                  :title="`Ver solo ${corto(s.nombre)}`"
                  @click="perfil.elegir(s.sucursal_id)"
                >
                  <td class="px-4 py-3 font-semibold">{{ corto(s.nombre) }}</td>
                  <td class="px-4 py-3">{{ porcentaje(s.cumplimiento_gerente) }}</td>
                  <td class="px-4 py-3">{{ porcentaje(s.cumplimiento_ama) }}</td>
                  <td class="px-4 py-3">{{ porcentaje(s.conformidad) }}</td>
                  <td class="px-4 py-3">{{ s.fallas }}</td>
                  <td class="px-4 py-3">{{ s.abiertas }}</td>
                  <td class="px-4 py-3">{{ horas(s.horas_solucion_promedio) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="grid gap-3 md:hidden">
            <button v-for="s in datos.sucursales" :key="s.sucursal_id" class="tarjeta p-4 text-left" @click="perfil.elegir(s.sucursal_id)">
              <p class="text-[17px] font-bold">{{ corto(s.nombre) }}</p>
              <dl class="mt-2 grid grid-cols-3 gap-x-3 gap-y-2 text-[13px]">
                <div><dt class="text-[var(--texto-3)]">Gerente</dt><dd class="font-semibold">{{ porcentaje(s.cumplimiento_gerente) }}</dd></div>
                <div><dt class="text-[var(--texto-3)]">Ama</dt><dd class="font-semibold">{{ porcentaje(s.cumplimiento_ama) }}</dd></div>
                <div><dt class="text-[var(--texto-3)]">Conformidad</dt><dd class="font-semibold">{{ porcentaje(s.conformidad) }}</dd></div>
                <div><dt class="text-[var(--texto-3)]">Fallas</dt><dd class="font-semibold">{{ s.fallas }}</dd></div>
                <div><dt class="text-[var(--texto-3)]">Abiertos</dt><dd class="font-semibold">{{ s.abiertas }}</dd></div>
                <div><dt class="text-[var(--texto-3)]">Solución</dt><dd class="font-semibold">{{ horas(s.horas_solucion_promedio) }}</dd></div>
              </dl>
            </button>
          </div>
          <p class="mt-3 text-[12.5px] text-[var(--texto-3)]">Toca una sucursal para ver solo esa.</p>
        </template>

        <!-- Fallas frecuentes -->
        <div v-else-if="ver === 'fallas'" class="tarjeta divide-y divide-[var(--linea)]">
          <div v-for="f in datos.fallas_frecuentes" :key="f.codigo" class="flex items-center justify-between gap-3 p-4">
            <span><strong class="etiqueta etiqueta-vino mr-2">{{ f.codigo }}</strong>{{ f.titulo }}</span>
            <span class="serif text-2xl">{{ f.veces }}</span>
          </div>
          <p v-if="!datos.fallas_frecuentes.length" class="p-4 text-sm text-[var(--texto-2)]">Sin fallas en el periodo.</p>
        </div>

        <!-- Reincidencias -->
        <div v-else-if="ver === 'reincidencias'" class="tarjeta divide-y divide-[var(--linea)]">
          <RouterLink
            v-for="r in datos.reincidencias"
            :key="`${r.habitacion_id}-${r.categoria}`"
            :to="`/habitacion/${r.habitacion_id}`"
            class="flex items-center justify-between gap-3 p-4"
          >
            <span><strong>{{ corto(r.sucursal_nombre) }} · Hab. {{ r.habitacion_numero }}</strong><br /><span class="text-sm text-[var(--texto-2)]">{{ r.categoria }} · {{ r.folios.join(', ') }}</span></span>
            <span class="serif text-2xl text-[var(--vino-texto)]">{{ r.veces }}×</span>
          </RouterLink>
          <p v-if="!datos.reincidencias.length" class="p-4 text-sm text-[var(--texto-2)]">Ninguna falla se repitió en la misma habitación.</p>
        </div>
      </div>
    </template>

    <!-- FINANZAS: gerentes, administración y propietarios (la ama de llaves no la ve). -->
    <ReporteFinanzas
      v-else-if="pestana === 'finanzas' && perfil.perfil && !perfil.esAma"
      :desde="hoyISO(dias)"
      :hasta="hoyISO()"
      :ver="ver"
    />
  </div>
</template>
