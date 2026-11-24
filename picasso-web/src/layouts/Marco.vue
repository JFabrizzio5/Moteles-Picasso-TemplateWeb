<script setup>
import { computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  mdiAccountOutline,
  mdiBedKingOutline,
  mdiCashMultiple,
  mdiChartLine,
  mdiCogOutline,
  mdiFileDocumentAlertOutline,
  mdiViewGridOutline,
} from '@mdi/js'

import Icono from '@/components/Icono.vue'
import Marca from '@/components/Marca.vue'
import SelectorSucursal from '@/components/SelectorSucursal.vue'
import { DEMO } from '@/lib/demo.js'
import { corto, ROLES } from '@/lib/formato.js'
import { colorSucursal } from '@/lib/sucursales.js'
import { useAuthStore } from '@/stores/auth.store.js'
import { usePerfilStore } from '@/stores/perfil.store.js'

const perfil = usePerfilStore()
const ruta = useRoute()
const router = useRouter()

onMounted(() => {
  if (useAuthStore().isAuthenticated) perfil.cargar().catch(() => {})
})

const menu = computed(() => {
  const rol = perfil.rol
  if (!rol) return []
  const items = []
  if (perfil.veTodas) items.push({ a: '/', texto: 'Panel', icono: mdiViewGridOutline })
  else items.push({ a: '/', texto: 'Cuartos', icono: mdiBedKingOutline })
  items.push({ a: '/folios', texto: 'Folios', icono: mdiFileDocumentAlertOutline })
  if (rol !== 'ama_llaves') items.push({ a: '/finanzas', texto: 'Finanzas', icono: mdiCashMultiple })
  if (rol !== 'ama_llaves') items.push({ a: '/reportes', texto: 'Reportes', icono: mdiChartLine })
  if (rol === 'admin') items.push({ a: '/admin', texto: 'Ajustes', icono: mdiCogOutline })
  items.push({ a: '/perfil', texto: 'Perfil', icono: mdiAccountOutline })
  return items
})

const EN_MEMORIA = ['InicioView', 'FoliosView', 'FinanzasView', 'ReportesView']
const activo = (a) => (a === '/' ? ruta.path === '/' : ruta.path.startsWith(a))
const inmersiva = computed(() => ruta.meta?.inmersiva)
const lugar = computed(() => {
  if (perfil.miSucursal) return corto(perfil.miSucursal.nombre)
  if (!perfil.veTodas) return ''
  return perfil.sucursalVista ? corto(perfil.sucursalVista.nombre) : 'Todas'
})
const colorLugar = computed(() => {
  const s = perfil.miSucursal ?? perfil.sucursalVista
  return s ? colorSucursal(s.id, perfil.sucursales) : null
})

// La franja «Estás viendo» va en las pantallas que cambian según la sucursal.
const conSelector = computed(() => perfil.veTodas && !inmersiva.value && ruta.meta?.porSucursal)
const colorFranja = computed(() =>
  perfil.sucursalVista ? colorSucursal(perfil.sucursalVista.id, perfil.sucursales) : 'var(--linea-fuerte)',
)

// Ligas viejas o de otras pantallas (…?sucursal=3): eligen la sucursal y se limpian.
watch(
  () => [ruta.query.sucursal, perfil.veTodas],
  ([id, veTodas]) => {
    if (!id || !veTodas) return
    perfil.elegir(id)
    const { sucursal: _quitar, ...resto } = ruta.query
    router.replace({ query: resto })
  },
  { immediate: true },
)
</script>

<template>
  <div class="fondo-app min-h-dvh">
    <header
      v-if="!inmersiva"
      class="sticky top-0 z-40 bg-[var(--barra)] text-[var(--sobre-barra)]"
      style="padding-top: env(safe-area-inset-top)"
    >
      <div class="contenedor flex h-[60px] items-center justify-between gap-4">
        <RouterLink to="/" class="flex min-w-0 items-center gap-3">
          <Marca :alto="38" />
          <span v-if="DEMO" class="rounded-full bg-[#fe7877] px-2 py-0.5 text-[10px] font-bold tracking-wider text-black">DEMO</span>
          <span v-if="lugar" class="etiqueta flex min-w-0 items-center gap-1.5 truncate !text-[12px] !text-white/70 sm:!text-[15px]">
            <span v-if="colorLugar" class="h-2 w-2 shrink-0 rounded-full" :style="{ background: colorLugar }" />{{ lugar }}
          </span>
        </RouterLink>
        <nav class="hidden items-center gap-1 md:flex">
          <RouterLink
            v-for="item in menu"
            :key="item.a"
            :to="item.a"
            class="boton-mono rounded-[10px] px-4 py-2 transition"
            :class="activo(item.a) ? 'bg-[var(--primario)] text-[var(--sobre-primario)]' : 'text-white/70 hover:text-white'"
          >
            {{ item.texto }}
          </RouterLink>
        </nav>
        <span v-if="perfil.perfil" class="etiqueta shrink-0 !text-[12px] !text-white/50 md:hidden">{{ ROLES[perfil.rol] }}</span>
      </div>
    </header>

    <!-- Estás viendo: la sucursal elegida vale para Panel, Folios, Finanzas y Reportes. -->
    <div
      v-if="conSelector"
      class="sticky z-30 border-b border-[var(--linea)] backdrop-blur transition-colors duration-300"
      :style="{
        top: 'calc(60px + env(safe-area-inset-top))',
        boxShadow: `inset 0 3px 0 ${colorFranja}`,
        background: perfil.sucursalVista
          ? `color-mix(in srgb, ${colorFranja} 9%, var(--fondo))`
          : 'color-mix(in srgb, var(--fondo) 95%, transparent)',
      }"
    >
      <div class="contenedor pt-2.5 pb-2"><SelectorSucursal /></div>
    </div>

    <main :class="inmersiva ? '' : 'pb-28 md:pb-16'">
      <!-- Las pantallas principales se quedan en memoria: al volver aparecen al instante
           con lo último que mostraron y se actualizan solas (onActivated). -->
      <RouterView v-slot="{ Component, route: actual }">
        <Transition name="pagina" mode="out-in">
          <KeepAlive :include="EN_MEMORIA" :max="6">
            <component :is="Component" :key="actual.path" />
          </KeepAlive>
        </Transition>
      </RouterView>
    </main>

    <!-- Navegación del celular: ícono y nombre siempre visibles -->
    <nav
      v-if="!inmersiva && menu.length"
      class="fixed inset-x-0 bottom-0 z-40 border-t border-white/10 bg-black/95 backdrop-blur md:hidden"
      style="padding-bottom: env(safe-area-inset-bottom)"
    >
      <div class="mx-auto grid max-w-md" :style="{ gridTemplateColumns: `repeat(${menu.length}, minmax(0, 1fr))` }">
        <RouterLink
          v-for="item in menu"
          :key="item.a"
          :to="item.a"
          class="group flex flex-col items-center gap-1 pt-2.5 pb-2 text-[11.5px] font-semibold transition-colors"
          :class="activo(item.a) ? 'text-[#fe7877]' : 'text-white/55'"
        >
          <span
            class="grid h-8 w-14 place-items-center rounded-full transition-all duration-300"
            :class="activo(item.a) ? 'bg-[#fe7877] text-black' : 'group-active:bg-white/10'"
          >
            <Icono :path="item.icono" :size="21" />
          </span>
          {{ item.texto }}
        </RouterLink>
      </div>
    </nav>
  </div>
</template>
