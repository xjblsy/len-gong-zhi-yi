<template>
  <div class="reports page">
    <van-nav-bar title="糖度战报" left-arrow fixed placeholder @click-left="$router.back()" />

    <van-loading v-if="loading" class="r-loading" />
    <template v-else>
      <div class="rp-card rp-head">
        <div class="rp-week">
          {{ data.week_start }} ~ {{ data.week_end }}
          <span v-if="!snapshot" class="rp-live">本周实时</span>
        </div>
      </div>

      <div class="rp-card">
        <div class="rp-title"><van-icon name="medal-o" /> 本周糖王 TOP3</div>
        <div v-if="data.top3?.length">
          <div v-for="(t, i) in data.top3" :key="t.user.id" class="rp-row">
            <span class="rp-rank" :class="'rank-' + (i + 1)">{{ i + 1 }}</span>
            <UserAvatar :src="t.user.avatar_url" :name="t.user.nickname" :size="30" />
            <span class="rp-name">{{ t.user.nickname }}</span>
            <span class="rp-val">+{{ t.points }}</span>
          </div>
        </div>
        <div v-else class="rp-empty">本周还没有糖度入账</div>
      </div>

      <div class="rp-card" v-if="data.gain_star">
        <div class="rp-title"><van-icon name="fire-o" /> 涨幅之星</div>
        <div class="rp-row">
          <UserAvatar :src="data.gain_star.user.avatar_url" :name="data.gain_star.user.nickname" :size="30" />
          <span class="rp-name">{{ data.gain_star.user.nickname }}</span>
          <span class="rp-val" :class="{ down: data.gain_star.points < 0 }">
            {{ data.gain_star.points > 0 ? '+' : '' }}{{ data.gain_star.points }}
          </span>
        </div>
      </div>

      <div class="rp-card" v-if="data.hottest">
        <div class="rp-title"><van-icon name="fire-o" /> 本周最热记录</div>
        <div class="rp-hot">
          <div class="rp-hot-content">「{{ data.hottest.content }}」</div>
          <div class="rp-hot-sub">
            by {{ data.hottest.author?.nickname }} · {{ data.hottest.interactions }} 次互动
          </div>
        </div>
      </div>

      <div class="rp-card">
        <div class="rp-title"><van-icon name="notes-o" /> 本周数据</div>
        <van-grid :column-num="2" :border="false">
          <van-grid-item>
            <div class="rp-num">{{ data.stats?.records }}</div>
            <div class="rp-label">新增记录</div>
          </van-grid-item>
          <van-grid-item>
            <div class="rp-num">{{ data.stats?.photos }}</div>
            <div class="rp-label">新增照片</div>
          </van-grid-item>
          <van-grid-item>
            <div class="rp-num">{{ data.stats?.quotes }}</div>
            <div class="rp-label">收录语录</div>
          </van-grid-item>
          <van-grid-item>
            <div class="rp-num">{{ data.stats?.total_points }}</div>
            <div class="rp-label">总加糖度</div>
          </van-grid-item>
        </van-grid>
      </div>

      <div class="rp-card" v-if="history.length > 1">
        <div class="rp-title"><van-icon name="clock-o" /> 历史战报</div>
        <van-cell
          v-for="h in history"
          :key="h.week_start"
          :title="'第 ' + h.week_start + ' 周'"
          is-link
          @click="loadWeek(h.week_start)"
        />
      </div>
    </template>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { showToast } from 'vant'
import { api } from '../api'
import UserAvatar from '../components/UserAvatar.vue'

const loading = ref(true)
const data = ref({ week_start: '', week_end: '', top3: [], gain_star: null, hottest: null, stats: {} })
const snapshot = ref(false)
const history = ref([])

async function loadWeek(weekStart) {
  loading.value = true
  try {
    const d = await api(weekStart ? '/reports/' + weekStart : '/reports')
    data.value = d.data
    snapshot.value = d.snapshot
  } catch (e) {
    showToast(e.message)
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  await loadWeek(null)
  try {
    const h = await api('/reports/history')
    history.value = h.items
  } catch (e) {
    /* 忽略 */
  }
})
</script>

<style scoped>
.r-loading { display: block; margin: 60px auto; }
.rp-card {
  background: #fff;
  border-radius: 12px;
  margin: 10px 12px;
  padding: 14px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}
.rp-head { background: linear-gradient(135deg, #e74c3c, #ff6b81); color: #fff; text-align: center; }
.rp-week { font-size: 16px; font-weight: 600; }
.rp-live {
  font-size: 11px;
  background: rgba(255, 255, 255, 0.25);
  border-radius: 8px;
  padding: 1px 8px;
  margin-left: 8px;
  font-weight: 400;
}
.rp-title { font-size: 14px; font-weight: 600; margin-bottom: 10px; color: #323233; }
.rp-row { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.rp-rank {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #f2f3f5;
  color: #969799;
  font-size: 12px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}
.rp-rank.rank-1 { background: #ffd700; color: #7a5b00; }
.rp-rank.rank-2 { background: #d8dbe0; color: #4a4f57; }
.rp-rank.rank-3 { background: #e8b48a; color: #7a4a1f; }
.rp-name { flex: 1; font-size: 14px; }
.rp-val { font-weight: 700; color: #ff4757; }
.rp-val.down { color: #07c160; }
.rp-empty { color: #969799; font-size: 13px; }
.rp-hot-content { font-size: 14px; line-height: 1.5; }
.rp-hot-sub { color: #969799; font-size: 12px; margin-top: 6px; }
.rp-num { font-size: 22px; font-weight: 700; color: #e74c3c; }
.rp-label { font-size: 12px; color: #969799; margin-top: 2px; }
</style>
