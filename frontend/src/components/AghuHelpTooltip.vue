<template>
  <span
    v-if="text && text.trim()"
    class="relative inline-flex items-center ml-1 align-middle"
    @mouseenter="aberto = true"
    @mouseleave="aberto = false"
  >
    <button
      type="button"
      @click.stop="aberto = !aberto"
      @blur="aberto = false"
      class="w-4 h-4 rounded-full bg-sky-100 hover:bg-sky-200 text-sky-800 border border-sky-300 text-[10px] font-extrabold inline-flex items-center justify-center leading-none cursor-help transition"
      :aria-label="text"
    >
      ?
    </button>
    <span
      v-if="aberto"
      role="tooltip"
      class="absolute z-50 bottom-full left-1/2 -translate-x-1/2 mb-1.5 w-60 p-2 rounded-lg bg-slate-900 text-white text-[11px] font-normal leading-snug shadow-lg pointer-events-none whitespace-normal text-left"
    >
      {{ text }}
    </span>
  </span>
</template>

<script setup lang="ts">
import { ref } from 'vue';

defineProps<{
  text?: string;
}>();

const aberto = ref(false);
</script>
