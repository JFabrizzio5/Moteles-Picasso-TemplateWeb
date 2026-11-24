<script setup>
// Submenú dentro de una pestaña: una cápsula con las opciones y la elegida
// resaltada. En el celular se desplaza de lado si no cabe.
defineProps({
  /** [{ valor, texto }] */
  opciones: { type: Array, required: true },
  modelValue: { type: String, required: true },
})
defineEmits(['update:modelValue'])
</script>

<template>
  <div class="sin-scroll -mx-4 overflow-x-auto px-4 sm:mx-0 sm:px-0">
    <div class="inline-flex min-w-max gap-1 rounded-[14px] bg-[var(--superficie-3)] p-1" role="tablist">
      <button
        v-for="o in opciones"
        :key="o.valor"
        role="tab"
        :aria-selected="modelValue === o.valor"
        class="h-9 rounded-[10px] px-4 text-[14px] font-semibold whitespace-nowrap transition"
        :class="
          modelValue === o.valor
            ? 'bg-[var(--superficie)] text-[var(--texto)] shadow-[0_1px_3px_rgb(0_0_0/0.12)]'
            : 'text-[var(--texto-2)] hover:text-[var(--texto)]'
        "
        @click="$emit('update:modelValue', o.valor)"
      >
        {{ o.texto }}
      </button>
    </div>
  </div>
</template>
