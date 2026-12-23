<template>
  <div class="members page">
    <van-nav-bar title="成员" fixed placeholder />
    <van-loading v-if="loading" class="m-loading" />
    <div v-else class="m-grid">
      <div v-for="m in items" :key="m.id" class="m-card" @click="$router.push('/members/' + m.id)">
        <UserAvatar :src="m.avatar_url" :name="m.display_name || m.nickname" :size="56" />
        <div class="m-name">{{ m.display_name || m.nickname }}</div>
        <div class="m-points">{{ m.total_points }} 糖度</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { showToast } from 'vant'
import { api } from '../api'
import { useLiveRefresh } from '../liveRefresh'
import UserAvatar from '../components/UserAvatar.vue'

const items = ref([])
const loading = ref(true)

async function load() {
  try {
    const data = await api('/members')
    items.value = data.items
  } catch (e) {
    showToast(e.message)
  } finally {
    loading.value = false
  }
}

/* 静默刷新：成员糖度随榜单联动变化 */
async function silentLoad() {
  try {
    const data = await api('/members')
    items.value = data.items
  } catch (e) {
    /* 静默 */
  }
}

useLiveRefresh(silentLoad)

onMounted(load)
</script>

<style scoped>
.m-loading { display: block; margin: 60px auto; }
.m-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  padding: 14px 12px;
}
.m-card {
  background: var(--card);
  border-radius: 12px;
  padding: 16px 8px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}
.m-name { font-size: 14px; font-weight: 600; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--text); }
.m-points { font-size: 12px; color: var(--rose); }
</style>
