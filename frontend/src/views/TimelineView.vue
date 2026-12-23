<template>
  <div class="timeline page">
    <van-nav-bar title="九一集英社" fixed placeholder>
      <template #left>
        <span class="nav-left" @click="$router.push('/reports')">战报</span>
      </template>
      <template #right>
        <span class="nav-left" @click="$router.push('/recycle')">回收站</span>
      </template>
    </van-nav-bar>

    <div class="tl-filter">
      <van-tabs v-model:active="activeTag" shrink @change="onTagChange">
        <van-tab v-for="t in tags" :key="t.value" :title="t.label" :name="t.value" />
      </van-tabs>
      <div class="tl-filter-row">
        <van-field
          v-model="keyword"
          placeholder="搜索经典语录、事件…"
          size="small"
          class="tl-search"
          clearable
          @update:model-value="reload"
        />
        <van-button size="small" plain type="primary" @click="showFilter = true">
          筛选<span v-if="filterCount" class="tl-filter-dot"></span>
        </van-button>
      </div>
    </div>

    <div v-if="reminders.length" class="tl-reminder">
      <div class="tl-reminder-head">🔔 即将到来的日子</div>
      <div
        v-for="r in reminders"
        :key="r.key"
        class="tl-reminder-item"
        :class="{ clickable: r.type === 'birthday' }"
        @click="r.type === 'birthday' && $router.push('/members/' + r.user_id)"
      >
        <span class="tl-reminder-days">{{ r.is_today ? '就是今天！' : `还有 ${r.days_until} 天` }}</span>
        <span class="tl-reminder-text">
          <template v-if="r.type === 'birthday'">🎂 {{ r.title }}</template>
          <template v-else>📅 {{ r.title }}</template>
          · {{ r.month }}月{{ r.day }}日
        </span>
      </div>
    </div>

    <van-pull-refresh v-model="refreshing" @refresh="reload">
      <van-list
        v-model:loading="loadingList"
        :finished="finished"
        :finished-text="items.length ? '没有更多史料了' : ''"
        @load="loadMore"
      >
        <template v-if="!items.length && finished && !hasActiveFilter">
          <div class="tl-cards">
            <div v-if="onThisDay.length" class="tl-card tl-card-memory">
              <div class="tl-card-title">📅 那年今日</div>
              <div v-for="r in onThisDay.slice(0, 3)" :key="r.id" class="tl-memory-item">
                <span class="tl-memory-year">{{ yearsAgo(r) }} 年前</span>
                <span class="tl-memory-text">{{ shortText(r.content) }}</span>
              </div>
            </div>
          </div>
        </template>

        <van-empty v-if="!items.length && finished && !onThisDay.length" description="还没有记录，发一条吧" />

        <template v-if="!items.length && finished && hasActiveFilter">
          <van-empty description="没有符合筛选的记录" />
        </template>

        <RecordCard
          v-for="r in items"
          :key="r.id"
          :record="r"
          @refresh="reload"
          @delete="confirmDelete(r)"
          @edit="goEdit(r)"
        />
      </van-list>
    </van-pull-refresh>

    <div class="tl-fab" @click="$router.push('/publish')">
      <van-icon name="plus" size="26" />
    </div>

    <van-popup v-model:show="showFilter" position="bottom" round class="tl-filter-pop">
      <div class="tl-filter-body">
        <h3>筛选</h3>
        <div class="tl-filter-section">
          <div class="tl-filter-label">按成员</div>
          <div class="tl-chips">
            <span class="tl-chip" :class="{ active: !memberFilter }" @click="memberFilter = null">全部</span>
            <span
              v-for="m in members"
              :key="m.id"
              class="tl-chip"
              :class="{ active: memberFilter?.id === m.id }"
              @click="memberFilter = m"
            >
              {{ m.display_name || m.nickname }}
            </span>
          </div>
        </div>
        <div class="tl-filter-section">
          <div class="tl-filter-label">按地点</div>
          <van-field v-model="locationFilter" placeholder="如：老地方火锅店" size="small" clearable class="tl-loc" />
        </div>
        <div class="tl-filter-section">
          <div class="tl-filter-label">按事件时间</div>
          <div class="tl-dates">
            <van-cell :title="startDate || '开始日期'" is-link size="small" class="tl-date-cell" @click="showStartPicker = true" />
            <span class="tl-date-sep">至</span>
            <van-cell :title="endDate || '结束日期'" is-link size="small" class="tl-date-cell" @click="showEndPicker = true" />
          </div>
        </div>
        <div class="tl-filter-actions">
          <van-button block plain @click="clearFilter">清空筛选</van-button>
          <van-button block type="primary" @click="applyFilter">确定</van-button>
        </div>
      </div>
    </van-popup>

    <van-popup v-model:show="showStartPicker" position="bottom" round>
      <van-date-picker
        v-model="startDateValues"
        title="开始日期"
        :min-date="new Date(2020, 0, 1)"
        :max-date="new Date()"
        @confirm="onStartConfirm"
        @cancel="showStartPicker = false"
      />
    </van-popup>
    <van-popup v-model:show="showEndPicker" position="bottom" round>
      <van-date-picker
        v-model="endDateValues"
        title="结束日期"
        :min-date="new Date(2020, 0, 1)"
        :max-date="new Date()"
        @confirm="onEndConfirm"
        @cancel="showEndPicker = false"
      />
    </van-popup>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { showConfirmDialog, showToast } from 'vant'
import { api } from '../api'
import { useLiveRefresh } from '../liveRefresh'
import RecordCard from '../components/RecordCard.vue'

const tags = [
  { label: '全部', value: '' },
  { label: '语录', value: '语录' },
  { label: '大事件', value: '大事件' },
  { label: '纪念日', value: '纪念日' }
]

const items = ref([])
const members = ref([])
const page = ref(1)
const pageSize = 10
const refreshing = ref(false)
const loadingList = ref(false)
const finished = ref(false)
const activeTag = ref('')
const keyword = ref('')
const memberFilter = ref(null)
const locationFilter = ref('')
const startDate = ref('')
const endDate = ref('')
const showFilter = ref(false)
const showStartPicker = ref(false)
const showEndPicker = ref(false)
const startDateValues = ref(['2026', '01', '01'])
const endDateValues = ref(['2026', '12', '31'])
const onThisDay = ref([])
const anniversaries = ref([])
const birthdays = ref([])

const reminders = computed(() => {
  const list = []
  for (const b of birthdays.value) {
    list.push({
      type: 'birthday',
      key: 'b' + b.id,
      title: `${b.display_name || b.nickname} 的生日`,
      month: b.birthday.month,
      day: b.birthday.day,
      days_until: b.birthday.days_until,
      is_today: b.birthday.is_today,
      user_id: b.id
    })
  }
  for (const a of anniversaries.value) {
    list.push({
      type: 'anni',
      key: 'a' + a.id,
      title: a.title,
      month: a.month,
      day: a.day,
      days_until: a.days_until,
      is_today: a.is_today
    })
  }
  return list.sort((x, y) => x.days_until - y.days_until)
})

const filterCount = computed(
  () =>
    (memberFilter.value ? 1 : 0) +
    (locationFilter.value.trim() ? 1 : 0) +
    (startDate.value ? 1 : 0) +
    (endDate.value ? 1 : 0)
)
const hasActiveFilter = computed(() => filterCount.value > 0)

function baseParams() {
  const p = {}
  if (activeTag.value) p.tag = activeTag.value
  if (keyword.value.trim()) p.q = keyword.value.trim()
  if (memberFilter.value) p.member_id = memberFilter.value.id
  if (locationFilter.value.trim()) p.location = locationFilter.value.trim()
  if (startDate.value) p.start_date = startDate.value
  if (endDate.value) p.end_date = endDate.value
  return p
}

/* 请求序号：reload 使在途的 loadMore 响应失效，避免替换与追加竞态造成重复 */
let fetchSeq = 0

async function fetchPage(p, append) {
  const my = ++fetchSeq
  const data = await api(
    '/records?page=' + p + '&page_size=' + pageSize + Object.entries(baseParams()).map(([k, v]) => `&${k}=${encodeURIComponent(v)}`).join('')
  )
  if (my !== fetchSeq) return null // 过期响应，丢弃
  if (append) {
    const seen = new Set(items.value.map((r) => r.id))
    items.value.push(...data.items.filter((r) => !seen.has(r.id)))
  } else {
    items.value = data.items
  }
  finished.value = items.value.length >= data.total
  return data
}

async function loadMore() {
  loadingList.value = true
  try {
    const data = await fetchPage(page.value, true)
    if (data) page.value += 1 // 响应被失效时不前进页码，避免跳页
  } catch (e) {
    showToast(e.message)
  } finally {
    loadingList.value = false
  }
}

async function reload() {
  page.value = 1
  fetchSeq += 1 // 使在途的 loadMore 失效
  try {
    await fetchPage(1, false)
    if (!hasActiveFilter.value && !keyword.value.trim() && !activeTag.value) {
      loadSpecials()
    }
  } catch (e) {
    showToast(e.message)
  } finally {
    refreshing.value = false
  }
}

/* 静默刷新：拉第 1 页（页大小覆盖已加载数量），不重置页码、不动滚动位置、无加载动画 */
async function silentRefresh() {
  const my = ++fetchSeq
  const size = Math.max(items.value.length, pageSize)
  try {
    const data = await api(
      '/records?page=1&page_size=' + size + Object.entries(baseParams()).map(([k, v]) => `&${k}=${encodeURIComponent(v)}`).join('')
    )
    if (my !== fetchSeq) return
    items.value = data.items
    finished.value = items.value.length >= data.total
    page.value = Math.ceil(size / pageSize) + 1 // 页码与新列表长度对齐，继续加载不重复不跳页
    if (!hasActiveFilter.value && !keyword.value.trim() && !activeTag.value) loadSpecials()
  } catch (e) {
    /* 静默 */
  }
}

/* 实时自动刷新：页面可见时每 30s 轮询 + 回前台/切回标签页立即刷新 */
useLiveRefresh(silentRefresh)

async function loadSpecials() {
  try {
    const [otd, ann, bd] = await Promise.all([
      api('/records/on-this-day'),
      api('/anniversaries'),
      api('/members/birthdays/upcoming?days=7')
    ])
    onThisDay.value = otd.items
    anniversaries.value = ann.items.filter((a) => a.days_until !== null && a.days_until <= 7)
    birthdays.value = bd.items
  } catch (e) {
    /* 卡片加载失败不影响主列表 */
  }
}

function onTagChange() {
  reload()
}

async function openMembers() {
  if (!members.value.length) {
    try {
      const data = await api('/members')
      members.value = data.items
    } catch (e) {
      showToast(e.message)
    }
  }
}

function applyFilter() {
  showFilter.value = false
  reload()
}

function clearFilter() {
  memberFilter.value = null
  locationFilter.value = ''
  startDate.value = ''
  endDate.value = ''
  reload()
}

function fmtPicker(v) {
  return `${v[0]}-${String(v[1]).padStart(2, '0')}-${String(v[2]).padStart(2, '0')}`
}

function onStartConfirm({ selectedValues }) {
  startDate.value = fmtPicker(selectedValues)
  showStartPicker.value = false
}

function onEndConfirm({ selectedValues }) {
  endDate.value = fmtPicker(selectedValues)
  showEndPicker.value = false
}

function yearsAgo(r) {
  const y = r.happened_at ? new Date(r.happened_at).getFullYear() : null
  return y ? new Date().getFullYear() - y : ''
}

function shortText(content) {
  const s = (content || '').replace(/\s+/g, ' ')
  return s.length > 30 ? s.slice(0, 30) + '…' : s
}

async function confirmDelete(r) {
  try {
    await showConfirmDialog({
      title: '删除这条记录？',
      message: '删除后进入回收站，7 天内可恢复',
      confirmButtonText: '删除',
      confirmButtonColor: '#ee0a24'
    })
    await api('/records/' + r.id, { method: 'DELETE' })
    showToast('已移入回收站')
    reload()
  } catch (e) {
    /* 取消或出错 */
  }
}

function goEdit(r) {
  localStorage.setItem('edit_record', JSON.stringify(r))
  location.hash = '#/publish'
}

onMounted(() => {
  openMembers()
  reload()
})
</script>

<style scoped>
.nav-left { font-size: 14px; color: var(--rose); }
.tl-filter { background: var(--card); padding: 0 12px 8px; }
.tl-filter-row { display: flex; gap: 8px; align-items: center; margin-top: 8px; }
.tl-search { flex: 1; background: var(--bg); border-radius: 8px; padding: 4px 10px; }
.tl-filter-dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--rose);
  margin-left: 4px;
  vertical-align: middle;
}
.tl-fab {
  position: fixed;
  right: 20px;
  bottom: 80px;
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: linear-gradient(135deg, #f77062, #fe5196);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 6px 14px rgba(235, 90, 119, 0.4);
  z-index: 10;
}
/* 生日/纪念日提醒横幅：始终可见（不依赖列表是否为空） */
.tl-reminder {
  background: linear-gradient(135deg, rgba(255, 215, 0, 0.12), rgba(255, 140, 120, 0.1));
  border: 1px solid rgba(255, 170, 60, 0.3);
  border-radius: 12px;
  margin: 10px 12px 2px;
  padding: 10px 12px;
}
.tl-reminder-head { font-size: 13px; font-weight: 700; color: #c77c1f; margin-bottom: 6px; }
.tl-reminder-item { display: flex; gap: 8px; align-items: baseline; font-size: 13px; padding: 3px 0; }
.tl-reminder-item.clickable { cursor: pointer; }
.tl-reminder-item.clickable:active { opacity: 0.7; }
.tl-reminder-days { color: #e6a23c; font-weight: 700; flex-shrink: 0; }
.tl-reminder-text { color: var(--text); word-break: break-all; }
.tl-cards { padding: 8px 12px 0; }
.tl-card {
  border-radius: 14px;
  padding: 12px 14px;
  margin-bottom: 10px;
}
.tl-card-memory {
  background: linear-gradient(135deg, rgba(247, 112, 98, 0.12), rgba(254, 81, 150, 0.12));
  border: 1px solid rgba(235, 90, 119, 0.2);
  transform: rotate(-0.6deg);
  position: relative;
}
/* 手账风：特殊卡片顶部一条胶带 */
.tl-card-memory::before {
  content: '';
  position: absolute;
  top: -9px;
  left: 50%;
  width: 34%;
  height: 14px;
  transform: translateX(-50%) rotate(-2.5deg);
  background: var(--tape);
  border: 1px solid rgba(0, 0, 0, 0.05);
  border-radius: 2px;
}
.tl-card-title { font-size: 14px; font-weight: 700; margin-bottom: 8px; color: var(--text); }
.tl-memory-item { display: flex; gap: 8px; font-size: 13px; margin-bottom: 6px; align-items: baseline; }
.tl-memory-year { color: var(--rose); font-weight: 600; flex-shrink: 0; }
.tl-memory-text { color: var(--text); word-break: break-all; }
.tl-filter-pop { background: var(--card); }
.tl-filter-body { padding: 20px 16px 24px; }
.tl-filter-body h3 { margin: 0 0 14px; }
.tl-filter-section { margin-bottom: 14px; }
.tl-filter-label { font-size: 13px; color: var(--sub); margin-bottom: 8px; }
.tl-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.tl-chip {
  background: var(--chip);
  border-radius: 12px;
  padding: 4px 12px;
  font-size: 13px;
  cursor: pointer;
  color: var(--text);
}
.tl-chip.active { background: var(--rose-soft); color: var(--rose); outline: 1px solid var(--rose); }
.tl-loc { background: var(--bg); border-radius: 8px; padding: 4px 10px; }
.tl-dates { display: flex; align-items: center; gap: 6px; }
.tl-date-cell { flex: 1; background: var(--bg); border-radius: 8px; }
.tl-date-sep { color: var(--sub); font-size: 12px; }
.tl-filter-actions { display: flex; gap: 10px; margin-top: 18px; }
.tl-filter-actions .van-button { flex: 1; }
</style>
