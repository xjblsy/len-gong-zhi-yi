<template>
  <div class="publish page">
    <van-nav-bar
      :title="isEdit ? '编辑记录' : '发布记录'"
      left-arrow
      fixed
      placeholder
      @click-left="goBack"
    />

    <van-cell-group inset class="p-section">
      <van-field
        v-model="form.content"
        rows="3"
        autosize
        type="textarea"
        maxlength="5000"
        show-word-limit
        label="内容"
        placeholder="经典语录、事件描述、碎碎念…"
      />
    </van-cell-group>

    <van-cell-group inset class="p-section">
      <van-cell title="照片" :label="uploadList.length ? `已选 ${uploadList.length} 张（最多 9 张）` : '最多 9 张'" />
      <div class="p-upload">
        <van-uploader
          v-model="uploadList"
          :max-count="9"
          multiple
          :max-size="15 * 1024 * 1024"
          :after-read="afterRead"
          @delete="onDeletePhoto"
          @oversize="showToast('单张照片不能超过 15MB')"
        />
      </div>
    </van-cell-group>

    <van-cell-group inset class="p-section">
      <van-field
        v-model="form.points"
        type="digit"
        label="糖度分值"
        placeholder="你的打分，其他成员可继续打分，最终取均值"
      />
      <van-cell
        title="事件时间"
        :value="fmtFull(form.happened_at)"
        is-link
        @click="showDatePicker = true"
      />
      <van-cell
        title="地点"
        :value="form.location_name || '选填'"
        is-link
        @click="showLocationPicker = true"
      />
      <van-cell title="标签" is-link :value="form.tag || '选填'" @click="showTagPicker = true" />
      <van-cell title="关联成员" :label="memberError" required>
        <div class="p-members">
          <span
            v-for="m in members"
            :key="m.id"
            class="p-member"
            :class="{ selected: form.member_ids.includes(m.id) }"
            @click="toggleMember(m)"
          >
            {{ m.display_name || m.nickname }}
          </span>
        </div>
      </van-cell>
    </van-cell-group>

    <div class="p-submit">
      <van-button round block type="primary" :loading="submitting" @click="submit">
        {{ isEdit ? '保存修改' : '发布并加分' }}
      </van-button>
    </div>

    <van-popup v-model:show="showDatePicker" position="bottom" round>
      <van-date-picker
        v-model="dateValues"
        type="datetime"
        title="事件时间"
        :min-date="new Date(2020, 0, 1)"
        :max-date="new Date()"
        @confirm="onDateConfirm"
        @cancel="showDatePicker = false"
      />
    </van-popup>

    <van-popup v-model:show="showLocationPicker" position="bottom" round>
      <div class="p-pop-body">
        <h3>地点</h3>
        <van-field
          v-model="form.location_name"
          placeholder="如：老地方火锅店（可留空）"
          maxlength="100"
        />
        <van-button block type="primary" @click="showLocationPicker = false">确定</van-button>
      </div>
    </van-popup>

    <van-popup v-model:show="showTagPicker" position="bottom" round>
      <div class="p-pop-body">
        <h3>标签</h3>
        <div class="p-tags">
          <span
            v-for="t in tags"
            :key="t"
            class="p-member"
            :class="{ selected: form.tag === t }"
            @click="form.tag = form.tag === t ? '' : t"
          >
            {{ t }}
          </span>
        </div>
        <van-button block type="primary" @click="showTagPicker = false">确定</van-button>
      </div>
    </van-popup>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { showToast } from 'vant'
import { api, fmtFull } from '../api'
import { burstConfetti } from '../confetti'

const router = useRouter()

const tags = ['语录', '大事件', '纪念日', '日常']
const form = reactive({
  content: '',
  points: '',
  happened_at: null,
  location_name: '',
  tag: '',
  member_ids: [],
  photo_ids: []
})

const members = ref([])
const uploadList = ref([])
const photoIdList = ref([])
const submitting = ref(false)
const memberError = ref('')
const showDatePicker = ref(false)
const showLocationPicker = ref(false)
const showTagPicker = ref(false)
const dateValues = ref(['2026', '12', '05', '12', '00'])
const isEdit = ref(false)
const editId = ref(null)

/** 客户端压缩：最长边 1920、JPEG 质量 0.85；比原图小才替换（省流量省磁盘） */
function compressImage(file) {
  return new Promise((resolve) => {
    if (!file || !file.type.startsWith('image/') || file.type === 'image/gif') return resolve(file)
    const url = URL.createObjectURL(file)
    const img = new Image()
    img.onload = () => {
      try {
        const maxSide = 1920
        let { width: w, height: h } = img
        const scale = Math.min(1, maxSide / Math.max(w, h))
        w = Math.round(w * scale)
        h = Math.round(h * scale)
        const canvas = document.createElement('canvas')
        canvas.width = w
        canvas.height = h
        const ctx = canvas.getContext('2d')
        ctx.fillStyle = '#fff'
        ctx.fillRect(0, 0, w, h)
        ctx.drawImage(img, 0, 0, w, h)
        URL.revokeObjectURL(url)
        canvas.toBlob((blob) => {
          if (blob && blob.size < file.size) {
            resolve(new File([blob], file.name.replace(/\.[^.]+$/, '') + '.jpg', { type: 'image/jpeg' }))
          } else {
            resolve(file)
          }
        }, 'image/jpeg', 0.85)
      } catch (e) {
        URL.revokeObjectURL(url)
        resolve(file)
      }
    }
    img.onerror = () => {
      URL.revokeObjectURL(url)
      resolve(file)
    }
    img.src = url
  })
}

/* 上传并发池：最多 3 张同时压缩+上传，避免多图同时处理卡住主线程和服务器 */
const uploadQueue = []
let uploading = 0
const MAX_CONCURRENT = 3

function afterRead(item) {
  uploadQueue.push(item)
  pumpUpload()
}

async function pumpUpload() {
  if (uploading >= MAX_CONCURRENT) return
  const item = uploadQueue.shift()
  if (!item) return
  uploading++
  try {
    item.status = 'uploading'
    const compressed = await compressImage(item.file)
    const fd = new FormData()
    fd.append('file', compressed)
    const data = await api('/photos', { method: 'POST', form: fd })
    item.url = data.thumb_url
    photoIdList.value.push(data.id)
    item.status = 'done'
  } catch (e) {
    showToast(e.message)
    item.status = 'failed'
    item.message = '上传失败'
  } finally {
    uploading--
    pumpUpload()
  }
}

function onDeletePhoto(item) {
  const idx = uploadList.value.indexOf(item)
  if (idx >= 0) photoIdList.value.splice(idx, 1)
}

function toggleMember(m) {
  const i = form.member_ids.indexOf(m.id)
  if (i >= 0) form.member_ids.splice(i, 1)
  else form.member_ids.push(m.id)
  memberError.value = ''
}

function onDateConfirm({ selectedValues }) {
  form.happened_at = new Date(...selectedValues.map(Number))
  showDatePicker.value = false
}

async function submit() {
  if (!form.content.trim()) return showToast('写点内容吧')
  const pts = parseInt(form.points, 10)
  if (!pts || pts < 1 || pts > 999) return showToast('糖度分值需为 1-999 的整数')
  if (!form.member_ids.length) return showToast('至少勾选一位关联成员')
  if (!form.happened_at) form.happened_at = new Date()

  const body = {
    content: form.content.trim(),
    points: pts,
    happened_at: fmtLocalISO(form.happened_at),
    location_name: form.location_name || null,
    tag: form.tag || null,
    member_ids: form.member_ids,
    photo_ids: photoIdList.value
  }
  submitting.value = true
  try {
    if (isEdit.value) {
      await api('/records/' + editId.value, { method: 'PUT', body })
      showToast('已保存修改')
    } else {
      await api('/records', { method: 'POST', body })
      showToast(`已发布，每位关联成员 +${pts} 糖度`)
      burstConfetti()
    }
    localStorage.removeItem('edit_record')
    router.replace('/')
  } catch (e) {
    showToast(e.message)
  } finally {
    submitting.value = false
  }
}

function fmtLocalISO(d) {
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}:00`
}

function goBack() {
  localStorage.removeItem('edit_record')
  router.back()
}

onMounted(async () => {
  const saved = localStorage.getItem('edit_record')
  if (saved) {
    try {
      const r = JSON.parse(saved)
      isEdit.value = true
      editId.value = r.id
      form.content = r.content
      form.points = String(r.points)
      form.happened_at = r.happened_at ? new Date(r.happened_at) : new Date()
      form.location_name = r.location_name || ''
      form.tag = r.tag || ''
      form.member_ids = (r.members || []).map((m) => m.id)
      form.photo_ids = (r.photos || []).map((p) => p.id)
      photoIdList.value = form.photo_ids
      uploadList.value = (r.photos || []).map((p) => ({ url: p.thumb_url }))
      localStorage.removeItem('edit_record')
    } catch (e) {
      /* 忽略 */
    }
  } else {
    form.happened_at = new Date()
  }
  try {
    const data = await api('/members')
    members.value = data.items
  } catch (e) {
    showToast(e.message)
  }
})
</script>

<style scoped>
.p-section { margin-top: 12px; }
.p-upload { padding: 12px 16px; }
.p-members { display: flex; flex-wrap: wrap; gap: 6px; padding-top: 6px; }
.p-member {
  background: var(--chip);
  border-radius: 12px;
  padding: 3px 10px;
  font-size: 13px;
  cursor: pointer;
  color: var(--text);
}
.p-member.selected {
  background: var(--rose-soft);
  color: var(--rose);
  outline: 1px solid var(--rose);
}
.p-submit { margin: 24px 16px; }
.p-pop-body { padding: 20px 16px; }
.p-pop-body h3 { margin: 0 0 12px; }
.p-tags { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 16px; }
</style>
