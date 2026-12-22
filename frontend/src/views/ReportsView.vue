<template>
  <div class="reports page">
    <van-nav-bar title="糖度战报" left-arrow fixed placeholder @click-left="$router.back()" />

    <van-tabs v-model:active="mode" class="rp-mode" @change="onModeChange">
      <van-tab title="周报" name="week" />
      <van-tab title="年报" name="year" />
    </van-tabs>

    <van-loading v-if="loading" class="r-loading" />

    <!-- 周报 -->
    <template v-else-if="mode === 'week'">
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

    <!-- 年报 -->
    <template v-else>
      <div class="rp-card rp-head">
        <div class="rp-week">
          {{ year }} 年度战报
          <span class="rp-year-switch" @click="cycleYear">切换年份</span>
        </div>
      </div>

      <div class="rp-card">
        <div class="rp-title"><van-icon name="chart-trending-o" /> 全年糖度曲线</div>
        <TrendChart v-if="yearData.months?.length" :data="yearData.months" />
      </div>

      <div class="rp-card">
        <div class="rp-title"><van-icon name="medal-o" /> 年度糖王榜</div>
        <div v-if="yearData.top?.length">
          <div v-for="t in yearData.top.slice(0, 10)" :key="t.user.id" class="rp-row">
            <span class="rp-rank" :class="'rank-' + Math.min(t.rank, 3)">{{ t.rank }}</span>
            <UserAvatar :src="t.user.avatar_url" :name="t.user.nickname" :size="30" />
            <span class="rp-name">{{ t.user.display_name || t.user.nickname }}</span>
            <span class="rp-val">+{{ t.points }}</span>
          </div>
        </div>
        <div v-else class="rp-empty">这一年还没有糖度入账</div>
      </div>

      <div class="rp-card">
        <div class="rp-title"><van-icon name="notes-o" /> 年度数据</div>
        <van-grid :column-num="3" :border="false">
          <van-grid-item>
            <div class="rp-num">{{ yearData.stats?.points }}</div>
            <div class="rp-label">总加糖度</div>
          </van-grid-item>
          <van-grid-item>
            <div class="rp-num">{{ yearData.stats?.records }}</div>
            <div class="rp-label">收录记录</div>
          </van-grid-item>
          <van-grid-item>
            <div class="rp-num">{{ yearData.stats?.photos }}</div>
            <div class="rp-label">收录照片</div>
          </van-grid-item>
        </van-grid>
      </div>
    </template>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { showToast } from 'vant'
import { api } from '../api'
import UserAvatar from '../components/UserAvatar.vue'
import TrendChart from '../components/TrendChart.vue'

const loading = ref(true)
const mode = ref('week')
const data = ref({ week_start: '', week_end: '', top3: [], gain_star: null, hottest: null, stats: {} })
const snapshot = ref(false)
const history = ref([])
const years = ref([])
const year = ref(new Date().getFullYear())
const yearData = ref({ months: [], top: [], stats: {} })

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

async function loadYear() {
  loading.value = true
  try {
    yearData.value = await api('/reports/yearly/' + year.value)
  } catch (e) {
    showToast(e.message)
  } finally {
    loading.value = false
  }
}

async function onModeChange() {
  if (mode.value === 'year') await loadYear()
  else await loadWeek(null)
}

function cycleYear() {
  if (!years.value.length) return
  const idx = years.value.indexOf(year.value)
  year.value = years.value[(idx + 1) % years.value.length]
  loadYear()
}

onMounted(async () => {
  await loadWeek(null)
  try {
    const [h, y] = await Promise.all([api('/reports/history'), api('/reports/years')])
    history.value = h.items
    years.value = y.years
    if (years.value.includes(year.value)) {
      // 预取年报，切换时秒开
      yearData.value = await api('/reports/yearly/' + year.value)
    }
  } catch (e) {
    /* 忽略 */
  }
})
</script>

<style scoped>
.r-loading { display: block; margin: 60px auto; }
.rp-mode { background: var(--card); }
.rp-card {
  background: var(--card);
  border-radius: 12px;
  margin: 10px 12px;
  padding: 14px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}
.rp-head { background: linear-gradient(135deg, #f77062, #fe5196); color: #fff; text-align: center; }
.rp-week { font-size: 16px; font-weight: 600; }
.rp-live {
  font-size: 11px;
  background: rgba(255, 255, 255, 0.25);
  border-radius: 8px;
  padding: 1px 8px;
  margin-left: 8px;
  font-weight: 400;
}
.rp-year-switch {
  font-size: 11px;
  background: rgba(255, 255, 255, 0.25);
  border-radius: 8px;
  padding: 1px 8px;
  margin-left: 8px;
  font-weight: 400;
  cursor: pointer;
}
.rp-title { font-size: 14px; font-weight: 600; margin-bottom: 10px; color: var(--text); }
.rp-row { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.rp-rank {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--chip);
  color: var(--sub);
  font-size: 12px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}
.rp-rank.rank-1 { background: #ffd700; color: #7a5b00; }
.rp-rank.rank-2 { background: #d8dbe0; color: #4a4f57; }
.rp-rank.rank-3 { background: #e8b48a; color: #7a4a1f; }
.rp-name { flex: 1; font-size: 14px; color: var(--text); }
.rp-val { font-weight: 700; color: var(--rose); }
.rp-val.down { color: #07c160; }
.rp-empty { color: var(--sub); font-size: 13px; }
.rp-hot-content { font-size: 14px; line-height: 1.5; color: var(--text); }
.rp-hot-sub { color: var(--sub); font-size: 12px; margin-top: 6px; }
.rp-num { font-size: 22px; font-weight: 700; color: #e0486a; }
.rp-label { font-size: 12px; color: var(--sub); margin-top: 2px; }
</style>
