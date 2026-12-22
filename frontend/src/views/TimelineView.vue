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
        <van-popover placement="bottom-end" theme="dark" :show-arrow="false">
          <template #reference>
            <van-button size="small" plain type="primary" @click="openMemberFilter">
              {{ memberFilterLabel }}
            </van-button>
          </template>
          <div class="tl-member-pop">
            <div class="tl-member-opt" @click="setMemberFilter(null)">全部成员</div>
            <div v-for="m in members" :key="m.id" class="tl-member-opt" @click="setMemberFilter(m)">
              {{ m.display_name || m.nickname }}
            </div>
          </div>
        </van-popover>
      </div>
    </div>

    <van-pull-refresh v-model="refreshing" @refresh="reload">
      <van-list
        v-model:loading="loadingList"
        :finished="finished"
        :finished-text="items.length ? '没有更多史料了' : ''"
        @load="loadMore"
      >
        <van-empty v-if="!items.length && finished" description="还没有记录，发一条吧" />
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
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { showConfirmDialog, showToast } from 'vant'
import { api } from '../api'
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

const memberFilterLabel = computed(() => memberFilter.value?.nickname || '按成员')

function baseParams() {
  const p = {}
  if (activeTag.value) p.tag = activeTag.value
  if (keyword.value.trim()) p.q = keyword.value.trim()
  if (memberFilter.value) p.member_id = memberFilter.value.id
  return p
}

async function fetchPage(p, append) {
  const data = await api(
    '/records?page=' + p + '&page_size=' + pageSize + Object.entries(baseParams()).map(([k, v]) => `&${k}=${encodeURIComponent(v)}`).join('')
  )
  if (append) items.value.push(...data.items)
  else items.value = data.items
  finished.value = items.value.length >= data.total
  return data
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
  try {
    await fetchPage(1, false)
  } catch (e) {
    showToast(e.message)
  } finally {
    refreshing.value = false
  }
}

function onTagChange() {
  reload()
}

function setMemberFilter(m) {
  memberFilter.value = m
  reload()
}

async function openMemberFilter() {
  if (!members.value.length) {
    try {
      const data = await api('/members')
      members.value = data.items
    } catch (e) {
      showToast(e.message)
    }
  }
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

onMounted(reload)
</script>

<style scoped>
.nav-left { font-size: 14px; color: #eb5a77; }
.tl-filter { background: #fff; padding: 0 12px 8px; }
.tl-filter-row { display: flex; gap: 8px; align-items: center; margin-top: 8px; }
.tl-search { flex: 1; background: #f6f7fb; border-radius: 8px; padding: 4px 10px; }
.tl-member-pop { padding: 6px 0; max-height: 260px; overflow-y: auto; }
.tl-member-opt { padding: 8px 20px; font-size: 14px; cursor: pointer; }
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
</style>
