<template>
  <van-image
    round
    :width="size"
    :height="size"
    :src="src || undefined"
    fit="cover"
    @click="$emit('click')"
  >
    <template #error>
      <div
        class="avatar-fallback"
        :style="{ width: size + 'px', height: size + 'px', fontSize: size * 0.42 + 'px' }"
      >
        {{ initial }}
      </div>
    </template>
  </van-image>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  name: { type: String, default: '?' },
  src: { type: String, default: null },
  size: { type: [Number, String], default: 40 }
})
defineEmits(['click'])

const initial = computed(() => (props.name || '?').slice(0, 1))
</script>

<style scoped>
.avatar-fallback {
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #e74c3c, #f39c12);
  color: #fff;
  font-weight: 600;
}
</style>
