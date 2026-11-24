<script setup>
// «Estás viendo»: una sola sucursal (o todas) para toda la app. Cada sucursal
// tiene su color, y el color de la elegida pinta la franja para que nunca haya
// duda de qué se está mirando.
import { computed, nextTick, ref, watch } from 'vue'

import { corto } from '@/lib/formato.js'
import { colorSucursal } from '@/lib/sucursales.js'
import { usePerfilStore } from '@/stores/perfil.store.js'

const props = defineProps({
  /** false donde solo tiene sentido una (Ajustes): sin «Todas» y con la primera de entrada. */
  todas: { type: Boolean, default: true },
})
const perfil = usePerfilStore()

const actual = computed(() => perfil.sucursalVista?.id ?? (props.todas ? null : (perfil.sucursales[0]?.id ?? null)))
const color = (id) => colorSucursal(id, perfil.sucursales)
const acento = computed(() => (actual.value ? color(actual.value) : 'var(--texto)'))

// En el celular las sucursales se desplazan: la elegida siempre a la vista.
const lista = ref(null)
watch(
  actual,
  async () => {
    await nextTick()
    lista.value?.querySelector('[aria-pressed="true"]')?.scrollIntoView({ block: 'nearest', inline: 'center' })
  },
  { immediate: true },
)
</script>

<template>
  <div class="flex items-center gap-3" :style="{ '--acento': acento }">
    <span class="etiqueta hidden shrink-0 !text-[13px] lg:inline">Estás viendo</span>
    <div ref="lista" class="sin-scroll -mx-1 flex flex-1 gap-1.5 overflow-x-auto px-1 py-0.5" role="group" aria-label="Sucursal que se ve">
      <button v-if="todas" class="chip-suc" :aria-pressed="actual === null" @click="perfil.elegir('')">
        <span class="h-2.5 w-2.5 rounded-full bg-[conic-gradient(#2563eb,#0f766e,#b45309,#7c3aed,#be185d,#0369a1,#2563eb)]" />
        Todas
      </button>
      <button
        v-for="s in perfil.sucursales"
        :key="s.id"
        class="chip-suc"
        :aria-pressed="actual === s.id"
        :style="{ '--c': color(s.id) }"
        @click="perfil.elegir(s.id)"
      >
        <span class="h-2.5 w-2.5 rounded-full" :style="{ background: 'var(--c)' }" />
        {{ corto(s.nombre) }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.chip-suc {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  gap: 7px;
  height: 34px;
  padding: 0 13px;
  border-radius: 999px;
  border: 1px solid var(--linea-fuerte);
  background: var(--superficie);
  font-size: 13.5px;
  font-weight: 600;
  color: var(--texto-2);
  white-space: nowrap;
  transition:
    background 0.15s,
    color 0.15s,
    border-color 0.15s;
}
.chip-suc:hover {
  color: var(--texto);
}
.chip-suc[aria-pressed='true'] {
  background: var(--c, var(--texto));
  border-color: var(--c, var(--texto));
  color: #fff;
}
.chip-suc[aria-pressed='true'] span {
  background: #fff !important;
}
:global([data-theme='dark']) .chip-suc[aria-pressed='true']:not([style]) {
  color: #000;
}
:global([data-theme='dark']) .chip-suc[aria-pressed='true']:not([style]) span {
  background: #000 !important;
}
</style>
