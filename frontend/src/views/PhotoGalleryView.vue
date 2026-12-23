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
      <van-empty v-if="!items.length && finished" description="还没有照片，去发一条带图的记录吧" />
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
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { showImagePreview, showToast } from 'vant'
import { api } from '../api'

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

/* 请求序号：切换成员筛选时使在途分页响应失效，避免新旧数据混杂 */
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
    await fetchPage(page.value, true)
    page.value += 1
  } catch (e) {
    showToast(e.message)
  } finally {
    loadingList.value = false
  }
}

function setAuthor(m) {
  authorFilter.value = m
  items.value = []
  page.value = 1
  finished.value = false
  ratios.value = {}
  fetchSeq += 1 // 使在途分页失效
  loadMore()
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
</style>
