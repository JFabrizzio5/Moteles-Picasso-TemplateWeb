<script setup>
// Finanzas dentro de Reportes: un reporte a la vez según el submenú (en el
// tiempo, por sucursal, gastos por categoría o PDF). La sucursal es la de
// «Estás viendo».
import { computed, onMounted, ref, watch } from 'vue'

import BotonPdf from '@/components/BotonPdf.vue'
import Esqueleto from '@/components/Esqueleto.vue'
import GraficaBarras from '@/components/GraficaBarras.vue'
import GraficaSerie from '@/components/GraficaSerie.vue'
import { CATEGORIA_GASTO, corto, dia, mensajeError, pesos } from '@/lib/formato.js'
import * as finanzas from '@/services/finanzas.js'
import { usePerfilStore } from '@/stores/perfil.store.js'

const props = defineProps({
  desde: { type: String, required: true },
  hasta: { type: String, required: true },
  /** tiempo | sucursales | categorias | pdf */
  ver: { type: String, default: 'tiempo' },
})
const perfil = usePerfilStore()
const sucursal = computed(() => perfil.filtroSucursal)
const cargando = ref(true)
const error = ref('')
const serie = ref(null)
const resumen = ref(null)
const analisis = ref(null)

const INGRESOS = { clave: 'ingresos', texto: 'Ingresos', color: 'var(--serie-ingresos)' }
const GASTOS = { clave: 'gastos', texto: 'Gastos', color: 'var(--serie-gastos)' }

async function cargar() {
  cargando.value = true
  error.value = ''
  const p = { desde: props.desde, hasta: props.hasta, sucursal_id: sucursal.value || undefined }
  try {
    ;[serie.value, resumen.value, analisis.value] = await Promise.all([
      finanzas.serie(p),
      finanzas.resumen(p),
      finanzas.analisisGastos(p),
    ])
  } catch (e) {
    error.value = mensajeError(e)
  } finally {
    cargando.value = false
  }
}
watch(() => [props.desde, props.hasta, sucursal.value], cargar)
onMounted(cargar)

const porSucursal = computed(() =>
  (resumen.value?.sucursales ?? []).map((s) => ({ etiqueta: corto(s.nombre), valores: { ingresos: s.ingresos, gastos: s.gastos } })),
)
const porCategoria = computed(() =>
  (analisis.value?.por_categoria ?? []).map((c) => ({ etiqueta: CATEGORIA_GASTO[c.categoria], valores: { gastos: c.total } })),
)
const pdf = (sucursalId) => `/finanzas/reporte.pdf?desde=${props.desde}&hasta=${props.hasta}${sucursalId ? `&sucursal_id=${sucursalId}` : ''}`
</script>

<template>
  <section class="mt-5">
    <p class="text-sm text-[var(--texto-2)]">Del {{ dia(desde) }} al {{ dia(hasta) }} · ingresos de Kairos, gastos registrados en Picasso.</p>

    <div v-if="resumen" class="mt-3 grid grid-cols-3 gap-2 sm:max-w-xl" :class="cargando ? 'opacity-60' : ''">
      <div class="tarjeta p-3 sm:p-4">
        <p class="etiqueta !text-[11px]">Ingresos</p>
        <p class="mt-1 text-[16px] font-bold text-[var(--bien)] sm:text-[19px]">{{ pesos(resumen.ingresos, true) }}</p>
      </div>
      <div class="tarjeta p-3 sm:p-4">
        <p class="etiqueta !text-[11px]">Gastos</p>
        <p class="mt-1 text-[16px] font-bold text-[var(--vino-texto)] sm:text-[19px]">{{ pesos(resumen.gastos, true) }}</p>
      </div>
      <div class="tarjeta p-3 sm:p-4">
        <p class="etiqueta !text-[11px]">Utilidad</p>
        <p class="mt-1 text-[16px] font-bold sm:text-[19px]">{{ pesos(resumen.utilidad, true) }}</p>
      </div>
    </div>

    <Esqueleto v-if="cargando && !serie" tipo="graficas" />
    <p v-else-if="error" class="mt-4 text-sm text-[var(--falla)]">{{ error }}</p>
    <div v-else-if="serie" class="mt-4 transition-opacity" :class="cargando ? 'opacity-60' : ''">
      <div v-if="ver === 'tiempo'" class="tarjeta p-4 sm:p-5">
        <p class="etiqueta etiqueta-vino mb-3">En el tiempo</p>
        <GraficaSerie :puntos="serie.puntos" :agrupado="serie.agrupado" />
      </div>

      <div v-else-if="ver === 'sucursales'" class="tarjeta p-4 sm:p-5">
        <p class="etiqueta etiqueta-vino mb-3">Por sucursal</p>
        <GraficaBarras :filas="porSucursal" :series="[INGRESOS, GASTOS]" />
      </div>

      <div v-else-if="ver === 'categorias'" class="tarjeta p-4 sm:p-5">
        <p class="etiqueta etiqueta-vino mb-3">Gastos por categoría</p>
        <GraficaBarras v-if="porCategoria.length" :filas="porCategoria" :series="[GASTOS]" />
        <p v-else class="text-sm text-[var(--texto-3)]">Sin gastos en el periodo.</p>
      </div>

      <!-- PDF: el de lo que se está viendo y, para quien ve todas, uno por sucursal. -->
      <div v-else-if="ver === 'pdf'" class="tarjeta p-4 sm:p-5">
        <p class="etiqueta etiqueta-vino mb-3">PDF del periodo</p>
        <BotonPdf
          :ruta="pdf(sucursal)"
          :nombre="`Finanzas-${perfil.sucursalVista ? corto(perfil.sucursalVista.nombre) : 'todas'}-${desde}-a-${hasta}.pdf`"
          :texto="perfil.sucursalVista ? `PDF de ${corto(perfil.sucursalVista.nombre)}` : perfil.veTodas ? 'PDF de todas las sucursales' : 'Descargar PDF'"
        />
        <template v-if="perfil.veTodas">
          <p class="mt-5 mb-2 text-[13px] font-semibold text-[var(--texto-2)]">Uno por sucursal, para imprimir o mandar a cada gerente</p>
          <div class="flex flex-wrap gap-2">
            <BotonPdf
              v-for="s in perfil.sucursales"
              :key="s.id"
              :ruta="pdf(s.id)"
              :nombre="`Finanzas-${corto(s.nombre)}-${desde}-a-${hasta}.pdf`"
              :texto="corto(s.nombre)"
            />
          </div>
        </template>
      </div>
    </div>
  </section>
</template>
