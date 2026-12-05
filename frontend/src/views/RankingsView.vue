<template>
  <div class="rankings page">
    <van-nav-bar title="糖度榜单" fixed placeholder />
    <van-tabs v-model:active="period" @change="load">
      <van-tab title="总榜" name="total" />
      <van-tab title="月榜" name="month" />
      <van-tab title="周榜" name="week" />
    </van-tabs>

    <div class="rk-banner" @click="$router.push('/reports')">
      <van-icon name="bar-chart-o" />
      <span>每周糖度战报已就绪，点此查看</span>
      <van-icon name="arrow" />
    </div>

    <van-loading v-if="loading" class="rk-loading" />
    <van-empty v-else-if="!items.length" description="还没有人获得糖度，快去发一条记录吧" />

    <div v-else class="rk-list">
      <div v-for="i in items" :key="i.user.id" class="rk-item" @click="$router.push('/members/' + i.user.id)">
        <div class="rk-rank" :class="'rank-' + Math.min(i.rank, 3)">{{ i.rank }}</div>
        <UserAvatar :src="i.user.avatar_url" :name="i.user.display_name || i.user.nickname" :size="44" />
        <div class="rk-info">
          <div class="rk-name">{{ i.user.display_name || i.user.nickname }}</div>
          <div class="rk-total">总糖度 {{ i.total_points }}</div>
        </div>
        <div class="rk-points" v-if="period !== 'total'">+{{ i.period_points }}</div>
        <div class="rk-points total" v-else>{{ i.total_points }}</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { showToast } from 'vant'
import { api } from '../api'
import UserAvatar from '../components/UserAvatar.vue'

const period = ref('total')
const items = ref([])
const loading = ref(true)

async function load() {
  loading.value = true
  try {
    const data = await api('/rankings?period=' + period.value)
    items.value = data.items
  } catch (e) {
    showToast(e.message)
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.rk-banner {
  margin: 10px 12px 0;
  background: linear-gradient(135deg, #fff5f5, #ffeef0);
  border: 1px solid #ffd4d9;
  color: #e74c3c;
  border-radius: 10px;
  padding: 10px 12px;
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.rk-banner .van-icon:last-child { margin-left: auto; }
.rk-loading { display: block; margin: 60px auto; }
.rk-list { padding: 10px 12px; }
.rk-item {
  display: flex;
  align-items: center;
  gap: 10px;
  background: #fff;
  border-radius: 12px;
  padding: 12px;
  margin-bottom: 8px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}
.rk-rank {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: #f2f3f5;
  color: #969799;
  font-size: 13px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.rk-rank.rank-1 { background: #ffd700; color: #7a5b00; }
.rk-rank.rank-2 { background: #d8dbe0; color: #4a4f57; }
.rk-rank.rank-3 { background: #e8b48a; color: #7a4a1f; }
.rk-info { flex: 1; min-width: 0; }
.rk-name { font-weight: 600; font-size: 15px; }
.rk-total { color: #969799; font-size: 12px; margin-top: 2px; }
.rk-points { font-size: 17px; font-weight: 700; color: #ff4757; }
.rk-points.total { color: #e74c3c; }
</style>
