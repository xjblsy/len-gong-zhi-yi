<template>
  <div class="gallery page">
    <van-nav-bar title="相册" fixed placeholder>
      <template #right>
        <van-popover placement="bottom-end" :show-arrow="false">
          <template #reference>
            <span class="g-filter-btn">{{ authorLabel }}</span>
          </template>
          <div class="g-pop">
            <div class="g-pop-opt" @click="setAuthor(null)">全部成员</div>
            <div v-for="m in members" :key="m.id" class="g-pop-opt" @click="setAuthor(m)">
              {{ m.display_name || m.nickname }}
            </div>
          </div>
        </van-popover>
      </template>
    </van-nav-bar>

    <van-list
      v-model:loading="loadingList"
      :finished="finished"
      finished-text="相册翻到底啦"
      @load="loadMore"
    >
      <van-empty v-if="!items.length && finished" description="还没有照片，去发一条带图的记录或点右下角直传吧" />
      <!-- 网格密度按照片总数自适应：越多照片格子越小，一屏能看到更多 -->
      <div class="g-grid" :class="'g-cols-' + gridCols" :style="{ gridTemplateColumns: 'repeat(' + gridCols + ', 1fr)' }">
        <div v-for="(p, i) in items" :key="p.id" class="g-cell" @click="preview(i)">
          <img
            :src="p.thumb_url"
            loading="lazy"
            alt=""
            class="g-img"
            :style="i in ratios ? { aspectRatio: ratios[i] } : null"
            @load="onImgLoad(i, $event)"
          />
        </div>
      </div>
    </van-list>

    <!-- 相册直传入口 -->
    <div class="g-fab" @click="openUpload">
      <van-icon name="photograph" size="24" />
    </div>

    <!-- 直传窗口：批量选图、并发上传、不挂动态直接进相册 -->
    <van-popup v-model:show="showUpload" position="bottom" round :close-on-click-overlay="false">
      <div class="gu-body">
        <h3>传照片到相册</h3>
        <van-uploader
          v-model="upList"
          multiple
          :max-count="30"
          :max-size="15 * 1024 * 1024"
          :after-read="afterRead"
          @oversize="showToast('单张照片不能超过 15MB')"
        />
        <p class="gu-tip">不挂动态，直接进相册；一次最多 30 张，多张同时上传</p>
        <van-progress v-if="upTotal" :percentage="upPercent" stroke-width="6" class="gu-progress" />
        <van-button block round type="primary" :disabled="uploading" @click="closeUpload">
          {{ uploading ? `正在上传 ${doneCount}/${upTotal}…` : doneCount ? `完成（已传 ${doneCount} 张）` : '完成' }}
        </van-button>
      </div>
    </van-popup>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { showImagePreview, showToast } from 'vant'
import { api } from '../api'
import { compressImage } from '../imageUtils'
import { useLiveRefresh } from '../liveRefresh'

const items = ref([])
const members = ref([])
const authorFilter = ref(null)
const page = ref(1)
const pageSize = 30
const loadingList = ref(false)
const finished = ref(false)
const ratios = ref({})
const totalCount = ref(0)

/* 照片总数越多列数越多：<60 张 2 列（大图手账风）→ 60+ 3 列 → 200+ 4 列 → 500+ 5 列 */
const gridCols = computed(() => {
  const t = totalCount.value
  if (t < 60) return 2
  if (t < 200) return 3
  if (t < 500) return 4
  return 5
})

const authorLabel = computed(() => (authorFilter.value ? authorFilter.value.nickname : '按成员'))

async function loadMembers() {
  try {
    const data = await api('/members')
    members.value = data.items
  } catch (e) {
    /* 忽略 */
  }
}

/* 请求序号：切换成员筛选/静默刷新时使在途分页响应失效，避免新旧数据混杂 */
let fetchSeq = 0

async function fetchPage(p, append) {
  const my = ++fetchSeq
  let url = '/photos/gallery?page=' + p + '&page_size=' + pageSize
  if (authorFilter.value) url += '&author_id=' + authorFilter.value.id
  const data = await api(url)
  if (my !== fetchSeq) return null // 过期响应丢弃
  if (append) {
    const seen = new Set(items.value.map((x) => x.id))
    items.value.push(...data.items.filter((x) => !seen.has(x.id)))
  } else {
    items.value = data.items
  }
  totalCount.value = data.total // 驱动网格列数自适应
  finished.value = items.value.length >= data.total
  return data
}

/* 照片按原比例显示（限制在 1:2 ~ 2:1 之间），加载后动态设格子比例 */
function onImgLoad(i, e) {
  const img = e.target
  if (!img.naturalWidth || !img.naturalHeight) return
  let r = img.naturalWidth / img.naturalHeight
  r = Math.min(2, Math.max(0.5, r))
  ratios.value = { ...ratios.value, [i]: (Math.round(r * 100) / 100).toFixed(2) }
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

/* 静默刷新：拉第 1 页（页大小覆盖已加载数量），保留滚动位置与筛选，无加载动画 */
async function silentRefresh() {
  const my = ++fetchSeq
  const size = Math.max(items.value.length, pageSize)
  let url = '/photos/gallery?page=1&page_size=' + size
  if (authorFilter.value) url += '&author_id=' + authorFilter.value.id
  try {
    const data = await api(url)
    if (my !== fetchSeq) return
    items.value = data.items
    totalCount.value = data.total
    finished.value = items.value.length >= data.total
    page.value = Math.ceil(size / pageSize) + 1 // 页码与新列表长度对齐
  } catch (e) {
    /* 静默 */
  }
}

useLiveRefresh(silentRefresh)

function resetGallery() {
  items.value = []
  page.value = 1
  finished.value = false
  ratios.value = {}
  fetchSeq += 1 // 使在途分页失效
  loadMore()
}

function setAuthor(m) {
  authorFilter.value = m
  resetGallery()
}

/* —— 相册直传：批量上传（并发 3、客户端压缩、keep=1 表示不挂动态长期保留）—— */
const showUpload = ref(false)
const upList = ref([])
const upQueue = ref([])
const upRunning = ref(0)
const MAX_CONCURRENT = 3
const upTotal = ref(0)
const doneCount = ref(0)
const uploading = computed(() => upRunning.value > 0 || upQueue.value.length > 0)
const upPercent = computed(() => (upTotal.value ? Math.round((doneCount.value / upTotal.value) * 100) : 0))

function openUpload() {
  upList.value = []
  upQueue.value = []
  upTotal.value = 0
  doneCount.value = 0
  showUpload.value = true
}

function afterRead(item) {
  upQueue.value.push(item)
  upTotal.value += 1
  pumpUpload()
}

async function pumpUpload() {
  if (upRunning.value >= MAX_CONCURRENT) return
  const item = upQueue.value.shift()
  if (!item) return
  upRunning.value++
  try {
    item.status = 'uploading'
    const compressed = await compressImage(item.file)
    const fd = new FormData()
    fd.append('file', compressed)
    await api('/photos?keep=1', { method: 'POST', form: fd })
    item.status = 'done'
    doneCount.value += 1
  } catch (e) {
    showToast(e.message)
    item.status = 'failed'
    item.message = '上传失败'
  } finally {
    upRunning.value--
    pumpUpload()
  }
}

function closeUpload() {
  showUpload.value = false
  if (doneCount.value) {
    showToast(`已传 ${doneCount.value} 张照片到相册`)
    resetGallery()
  }
}

function preview(i) {
  showImagePreview({
    images: items.value.map((p) => p.file_url),
    startPosition: i,
    closeable: true
  })
}

onMounted(() => {
  loadMembers()
  loadMore()
})
</script>

<style scoped>
.g-filter-btn { font-size: 14px; color: #eb5a77; }
.g-pop { padding: 6px 0; max-height: 260px; overflow-y: auto; }
.g-pop-opt { padding: 8px 20px; font-size: 14px; cursor: pointer; }
.g-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px 10px;
  padding: 14px 12px;
}
/* 密度自适应：列数越多，间距与拍立得边框越紧凑，照片本身占比更大 */
.g-cols-3 { gap: 13px 9px; padding: 12px 10px; }
.g-cols-4 { gap: 10px 7px; padding: 10px 8px; }
.g-cols-5 { gap: 8px 6px; padding: 8px 6px; }
.g-cols-4 .g-cell, .g-cols-5 .g-cell { padding: 3px 3px 7px; }
.g-cols-5 .g-cell::before { top: -6px; height: 9px; }
/* 手账风：拍立得小照片 + 胶带 + 随机倾斜 */
.g-cell {
  position: relative;
  background: var(--polaroid);
  padding: 5px 5px 11px;
  border-radius: 4px;
  box-shadow: 0 3px 8px rgba(0, 0, 0, 0.14);
}
.g-cell:nth-child(3n + 1) { transform: rotate(-1.8deg); }
.g-cell:nth-child(3n + 2) { transform: rotate(1.6deg); }
.g-cell:nth-child(3n) { transform: rotate(-0.8deg); }
.g-cell:nth-child(4n) { transform: rotate(2.2deg); }
.g-cell::before {
  content: '';
  position: absolute;
  top: -8px;
  left: 50%;
  width: 46%;
  height: 12px;
  transform: translateX(-50%) rotate(-4deg);
  background: var(--tape);
  border: 1px solid rgba(0, 0, 0, 0.05);
  border-radius: 2px;
}
.g-img {
  display: block;
  width: 100%;
  aspect-ratio: 1; /* 未加载时占位，加载后由 inline style 覆盖为原比例 */
  border-radius: 2px;
  overflow: hidden;
  object-fit: cover;
}
/* 直传入口：右下角悬浮按钮（与动态页 + 号呼应） */
.g-fab {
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
.gu-body { padding: 20px 16px 24px; background: var(--card); }
.gu-body h3 { margin: 0 0 12px; }
.gu-tip { font-size: 12px; color: var(--sub); margin: 10px 0; }
.gu-progress { margin-bottom: 14px; }
</style>
