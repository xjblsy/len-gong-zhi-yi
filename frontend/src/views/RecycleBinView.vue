<template>
  <div class="recycle page">
    <van-nav-bar title="回收站" left-arrow fixed placeholder @click-left="$router.back()" />
    <div class="rc-tip">
      <van-icon name="info-o" />
      删除的记录会在这里保留 7 天，之后自动彻底清除
    </div>

    <van-empty v-if="!loading && !items.length" description="回收站空空如也" />

    <div v-for="r in items" :key="r.id" class="rb-item">
      <div class="rb-head">
        <b>{{ r.author?.nickname }}</b>
        <span class="rb-time">{{ fmtTime(r.happened_at) }}</span>
        <van-tag plain type="danger" v-if="r.tag">{{ r.tag }}</van-tag>
      </div>
      <div class="rb-content">{{ r.content }}</div>
      <div class="rb-meta" v-if="r.points">+{{ r.points }} 糖度 · 关联 {{ r.members?.length }} 人</div>
      <div class="rb-actions">
        <van-button size="small" type="primary" plain @click="restore(r)">恢复</van-button>
        <span class="rb-deleted-at">删除于 {{ fmtTime(r.deleted_at) }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { showToast } from 'vant'
import { api, fmtTime } from '../api'

const items = ref([])
const loading = ref(true)

async function load() {
  try {
    const data = await api('/records/recycled')
    items.value = data.items
  } catch (e) {
    showToast(e.message)
  } finally {
    loading.value = false
  }
}

async function restore(r) {
  try {
    await api('/records/' + r.id + '/restore', { method: 'POST' })
    showToast('已恢复')
    load()
  } catch (e) {
    showToast(e.message)
  }
}

onMounted(load)
</script>

<style scoped>
.rc-tip {
  margin: 10px 12px;
  background: #fff7e6;
  border: 1px solid #ffd591;
  color: #ad6800;
  border-radius: 8px;
  padding: 8px 12px;
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.rb-item {
  background: var(--card);
  border-radius: 12px;
  margin: 10px 12px;
  padding: 12px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}
.rb-head { display: flex; align-items: center; gap: 8px; font-size: 14px; color: var(--text); }
.rb-time { color: var(--sub); font-size: 12px; margin-left: auto; }
.rb-content {
  margin: 8px 0;
  font-size: 14px;
  color: var(--text);
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.rb-meta { font-size: 12px; color: var(--rose); margin-bottom: 8px; }
.rb-actions { display: flex; align-items: center; gap: 10px; }
.rb-deleted-at { color: var(--sub); font-size: 12px; margin-left: auto; }
</style>
