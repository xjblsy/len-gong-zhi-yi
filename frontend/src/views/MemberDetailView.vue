<template>
  <div class="mdetail page">
    <van-nav-bar title="成员主页" left-arrow fixed placeholder @click-left="$router.back()" />

    <div class="md-header">
      <UserAvatar :src="profile.avatar_url" :name="profile.display_name || profile.nickname" :size="72" />
      <div class="md-name">{{ profile.display_name || profile.nickname }}</div>
      <div class="md-sub">@{{ profile.username }} · 总糖度 {{ profile.total_points }}</div>
    </div>

    <van-tabs v-model:active="tab">
      <van-tab title="TA 的记录" name="records" />
      <van-tab title="TA 的金句" name="quotes" />
      <van-tab title="我们的共同回忆" name="common" />
      <van-tab title="加分明细" name="points" />
    </van-tabs>

    <template v-if="tab !== 'points'">
      <van-pull-refresh v-model="refreshing" @refresh="reload">
        <van-list
          v-model:loading="loadingList"
          :finished="finished"
          finished-text="没有更多了"
          @load="loadMore"
        >
          <van-empty v-if="!items.length && finished" description="还没有记录" />
          <RecordCard v-for="r in items" :key="r.id" :record="r" @refresh="reload" @delete="onDelete" />
        </van-list>
      </van-pull-refresh>
    </template>

    <template v-else>
      <div class="md-points" v-if="points.length">
        <div v-for="p in points" :key="p.id" class="md-point-item">
          <div class="md-p-num" :class="{ minus: p.points < 0 }">{{ p.points > 0 ? '+' : '' }}{{ p.points }}</div>
          <div class="md-p-body">
            <div class="md-p-text">
              <template v-if="p.record">{{ p.record.content }}</template>
              <template v-else>人工修正</template>
            </div>
            <div class="md-p-time">{{ fmtTime(p.created_at) }}</div>
          </div>
        </div>
      </div>
      <van-empty v-else description="暂无加分明细" />
    </template>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { showToast } from 'vant'
import { api, fmtTime } from '../api'
import RecordCard from '../components/RecordCard.vue'
import UserAvatar from '../components/UserAvatar.vue'

const route = useRoute()
const memberId = route.params.id

const profile = reactive({ username: '', nickname: '', avatar_url: null, total_points: 0 })
const tab = ref('records')
const items = ref([])
const points = ref([])
const page = ref(1)
const pageSize = 10
const loadingList = ref(false)
const finished = ref(false)
const refreshing = ref(false)

function queryPath() {
  if (tab.value === 'points') return ''
  if (tab.value === 'records') return `/records?author_id=${memberId}`
  if (tab.value === 'quotes') return `/records?author_id=${memberId}&tag=${encodeURIComponent('语录')}`
  return `/records?common_with=${memberId}`
}

async function fetchPage(p, append) {
  const data = await api(queryPath() + '&page=' + p + '&page_size=' + pageSize)
  if (append) items.value.push(...data.items)
  else items.value = data.items
  finished.value = items.value.length >= data.total
}

async function loadMore() {
  loadingList.value = true
  try {
    await fetchPage(page.value, true)
    page.value += 1
  } catch (e) {
    showToast(e.message)
  } finally {
    loadingList.value = false
  }
}

async function reload() {
  page.value = 1
  if (tab.value === 'points') {
    try {
      const data = await api('/members/' + memberId + '/points')
      points.value = data.items
    } catch (e) {
      showToast(e.message)
    }
    refreshing.value = false
    return
  }
  try {
    await fetchPage(1, false)
  } catch (e) {
    showToast(e.message)
  } finally {
    refreshing.value = false
  }
}

async function onDelete() {
  reload()
}

onMounted(async () => {
  try {
    const data = await api('/members/' + memberId)
    Object.assign(profile, data.user)
  } catch (e) {
    showToast(e.message)
  }
  reload()
})
</script>

<script>
export default {
  watch: {
    '$route.params.id'(val) {
      location.reload()
    }
  }
}
</script>

<style scoped>
.md-header {
  background: #fff;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 24px 0 16px;
}
.md-name { font-size: 20px; font-weight: 700; }
.md-sub { color: #969799; font-size: 13px; }
.md-points { padding: 10px 12px; }
.md-point-item {
  display: flex;
  align-items: center;
  gap: 10px;
  background: #fff;
  border-radius: 10px;
  padding: 10px 12px;
  margin-bottom: 8px;
}
.md-p-num {
  color: #ff4757;
  font-weight: 700;
  font-size: 16px;
  flex-shrink: 0;
}
.md-p-num.minus { color: #07c160; }
.md-p-body { min-width: 0; }
.md-p-text {
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}
.md-p-time { color: #969799; font-size: 11px; margin-top: 2px; }
</style>
