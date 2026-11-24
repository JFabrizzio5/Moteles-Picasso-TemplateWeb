<script setup>
// Pestañas principales de una pantalla: ícono y texto, subrayado en la activa.
// En el celular se desplazan de lado si no caben.
import Icono from '@/components/Icono.vue'

defineProps({
  /** [{ valor, texto, icono? }] */
  opciones: { type: Array, required: true },
  modelValue: { type: String, required: true },
})
defineEmits(['update:modelValue'])
</script>

<template>
  <div class="sin-scroll -mx-4 overflow-x-auto px-4 sm:mx-0 sm:px-0">
    <div class="flex min-w-max gap-1 border-b border-[var(--linea)]" role="tablist">
      <button
        v-for="o in opciones"
        :key="o.valor"
        role="tab"
        :aria-selected="modelValue === o.valor"
        class="-mb-px flex items-center gap-2 border-b-2 px-4 pt-2 pb-3 text-[15px] font-semibold whitespace-nowrap transition-colors sm:px-5"
        :class="
          modelValue === o.valor
            ? 'border-[var(--texto)] text-[var(--texto)]'
            : 'border-transparent text-[var(--texto-3)] hover:text-[var(--texto-2)]'
        "
        @click="$emit('update:modelValue', o.valor)"
      >
        <Icono v-if="o.icono" :path="o.icono" :size="19" />
        {{ o.texto }}
      </button>
    </div>
  </div>
</template>
