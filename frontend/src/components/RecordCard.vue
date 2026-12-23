<template>
  <div class="record-card">
    <div class="rc-header" @click="goMember(record.author)">
      <UserAvatar :src="record.author?.avatar_url" :name="record.author?.nickname" :size="38" />
      <div class="rc-meta">
        <div class="rc-author">{{ record.author?.display_name || record.author?.nickname }}</div>
        <div class="rc-time">
          {{ fmtTime(record.happened_at) }}
          <template v-if="record.location_name">
            · <van-icon name="location-o" /> {{ record.location_name }}
          </template>
        </div>
      </div>
      <van-tag v-if="record.tag" plain type="danger" class="rc-tag">{{ record.tag }}</van-tag>
      <div class="rc-points" v-if="record.points > 0" @click="openScores">
        +{{ record.points }}<span v-if="record.score_count > 1" class="rc-points-n">·{{ record.score_count }}人</span>
      </div>
    </div>

    <div class="rc-content">{{ record.content }}</div>

    <div class="rc-photos" v-if="record.photos?.length" :class="'n' + photosGridClass">
      <div
        v-for="(p, i) in record.photos"
        :key="p.id"
        class="rc-photo"
        :class="'pos-' + Math.min(i, 8)"
        @click="preview(i)"
      >
        <img
          :src="p.thumb_url"
          loading="lazy"
          alt=""
          class="rc-photo-img"
          :style="singlePhotoStyle"
          @load="onPhotoLoad"
        />
      </div>
    </div>

    <div class="rc-members" v-if="record.members?.length">
      <span class="rc-members-label">涉及</span>
      <span
        v-for="m in record.members"
        :key="m.id"
        class="rc-member"
        @click="goMember(m)"
      >
        {{ m.display_name || m.nickname }}
      </span>
    </div>

    <div class="rc-footer">
      <div class="rc-reactions">
        <span
          v-for="r in record.reactions"
          :key="r.emoji"
          class="rc-reaction"
          :class="{ active: r.mine }"
          @click="react(r.emoji)"
        >
          {{ r.emoji }} {{ r.count }}
        </span>
        <span class="rc-reaction add" @click="react(activeEmoji)">{{ activeEmoji }}</span>
        <span class="rc-comment-count" @click="toggleComments">
          <van-icon name="comment-o" /> {{ record.comments_count || '' }}
        </span>
      </div>
      <div class="rc-actions">
        <van-icon name="edit" @click="$emit('edit', record)" />
        <van-icon name="delete-o" @click="$emit('delete', record)" />
      </div>
    </div>

    <div class="rc-comments" v-if="showComments">
      <div v-for="c in comments" :key="c.id" class="rc-comment">
        <div class="rc-comment-main">
          <b>{{ c.user?.nickname }}：</b>{{ c.content }}
        </div>
        <span class="rc-comment-meta">
          {{ fmtTime(c.created_at) }}
          <span class="rc-comment-del" @click="removeComment(c)">删除</span>
        </span>
      </div>
      <van-field
        v-model="commentText"
        placeholder="说点什么…"
        size="small"
        class="rc-comment-input"
      >
        <template #button>
          <van-button size="small" type="primary" :disabled="!commentText.trim()" @click="sendComment">
            发送
          </van-button>
        </template>
      </van-field>
    </div>

    <van-popup v-model:show="showScores" position="bottom" round class="rc-score-pop">
      <div class="rc-score-body">
        <h3 class="rc-score-title">糖度打分</h3>
        <div class="rc-score-avg">
          当前糖度 <b>+{{ record.points }}</b>
          <span class="rc-score-sub">（{{ record.score_count }} 人打分的均值）</span>
        </div>
        <div class="rc-score-list">
          <div v-for="s in record.scores" :key="s.user?.id" class="rc-score-item">
            <span class="rc-score-name">{{ s.user?.nickname }}{{ s.mine ? '（我）' : '' }}</span>
            <span class="rc-score-val">+{{ s.points }}</span>
          </div>
        </div>
        <div class="rc-score-input-row">
          <van-field
            v-model="scoreInput"
            type="digit"
            label="我的打分"
            placeholder="1-999"
            size="small"
            class="rc-score-input"
          />
          <van-button
            size="small"
            type="primary"
            :loading="scoreSubmitting"
            :disabled="!scoreValid"
            @click="submitScore"
          >
            {{ myScore ? '改分' : '打分' }}
          </van-button>
        </div>
      </div>
    </van-popup>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { showConfirmDialog, showImagePreview, showToast } from 'vant'
import { api, fmtTime } from '../api'
import UserAvatar from './UserAvatar.vue'

const props = defineProps({ record: { type: Object, required: true } })
const emit = defineEmits(['delete', 'edit', 'refresh'])

const showComments = ref(false)
const commentText = ref('')
const comments = ref([])
const activeEmoji = ref('❤️')
const showScores = ref(false)
const scoreInput = ref('')
const scoreSubmitting = ref(false)

const myScore = computed(() => props.record.scores?.find((s) => s.mine)?.points ?? null)
const scoreValid = computed(() => {
  const n = parseInt(scoreInput.value, 10)
  return Number.isInteger(n) && n >= 1 && n <= 999
})

function openScores() {
  scoreInput.value = myScore.value != null ? String(myScore.value) : ''
  showScores.value = true
}

async function submitScore() {
  if (!scoreValid.value) return
  scoreSubmitting.value = true
  try {
    await api(`/records/${props.record.id}/scores`, {
      method: 'POST',
      body: { points: parseInt(scoreInput.value, 10) }
    })
    showScores.value = false
    showToast('打分成功')
    emit('refresh')
  } catch (e) {
    showToast(e.message)
  } finally {
    scoreSubmitting.value = false
  }
}

/* 照片预览优化：1 张按原比例放大显示，2 张两列，4 张 2×2，其余三列拼贴 */
const photosGridClass = computed(() => {
  const n = props.record.photos?.length || 0
  if (n === 1) return 1
  if (n === 2) return 2
  if (n === 4) return 4
  return 3
})

/* 单图：加载后按原图比例显示（限制在 3:4 ~ 4:3 之间，极端比例温和裁切） */
const singleRatio = ref('')
const singlePhotoStyle = computed(() => {
  if (props.record.photos?.length === 1 && singleRatio.value) {
    return { aspectRatio: singleRatio.value }
  }
  return null
})

function onPhotoLoad(e) {
  if (props.record.photos?.length !== 1) return
  const img = e.target
  if (!img.naturalWidth || !img.naturalHeight) return
  let r = img.naturalWidth / img.naturalHeight
  r = Math.min(4 / 3, Math.max(3 / 4, r))
  singleRatio.value = (Math.round(r * 100) / 100).toFixed(2)
}

async function preview(i) {
  showImagePreview({
    images: props.record.photos.map((p) => p.file_url),
    startPosition: i,
    closeable: true
  })
}

function goMember(m) {
  if (!m) return
  location.hash = '#/members/' + m.id
}

async function react(emoji) {
  try {
    await api(`/records/${props.record.id}/reactions`, { method: 'POST', body: { emoji } })
    emit('refresh')
  } catch (e) {
    showToast(e.message)
  }
}

async function toggleComments() {
  if (!showComments.value) {
    try {
      const data = await api(`/records/${props.record.id}`)
      comments.value = data.comments
    } catch (e) {
      showToast(e.message)
    }
  }
  showComments.value = !showComments.value
}

async function sendComment() {
  try {
    const data = await api(`/records/${props.record.id}/comments`, {
      method: 'POST',
      body: { content: commentText.value.trim() }
    })
    comments.value = data.comments
    commentText.value = ''
    emit('refresh')
  } catch (e) {
    showToast(e.message)
  }
}

async function removeComment(c) {
  try {
    await showConfirmDialog({
      title: '删除这条评论？',
      message: c.content,
      confirmButtonText: '删除',
      confirmButtonColor: '#ee0a24'
    })
    await api(`/records/${props.record.id}/comments/${c.id}`, { method: 'DELETE' })
    const data = await api(`/records/${props.record.id}`)
    comments.value = data.comments
    emit('refresh')
  } catch (e) {
    /* 取消或出错 */
  }
}
</script>

<style scoped>
.record-card {
  background: var(--card);
  border-radius: 16px 14px 15px 13px;
  margin: 12px 12px;
  padding: 14px;
  box-shadow: 0 2px 10px rgba(235, 90, 119, 0.07);
}
.rc-header {
  display: flex;
  align-items: center;
  gap: 8px;
}
.rc-meta { flex: 1; min-width: 0; }
.rc-author { font-weight: 600; font-size: 15px; color: var(--text); }
.rc-time { color: var(--sub); font-size: 12px; margin-top: 2px; }
.rc-tag { margin-left: auto; }
.rc-points {
  background: linear-gradient(135deg, #f77062, #fe5196);
  color: #fff;
  border-radius: 10px;
  padding: 1px 8px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.rc-points-n { font-weight: 400; opacity: 0.9; font-size: 11px; }
.rc-score-pop { background: var(--card); }
.rc-score-body { padding: 20px 16px 24px; }
.rc-score-title { margin: 0 0 12px; font-size: 16px; }
.rc-score-avg { font-size: 14px; color: var(--text); margin-bottom: 12px; }
.rc-score-avg b {
  color: var(--rose);
  font-size: 18px;
  background: var(--rose-soft);
  border-radius: 8px;
  padding: 0 8px;
  margin: 0 4px;
}
.rc-score-sub { color: var(--sub); font-size: 12px; }
.rc-score-list { margin-bottom: 14px; max-height: 220px; overflow-y: auto; }
.rc-score-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: var(--bg-soft);
  border-radius: 8px;
  padding: 7px 12px;
  margin-bottom: 6px;
  font-size: 14px;
}
.rc-score-name { color: var(--text); }
.rc-score-val { color: var(--rose); font-weight: 600; }
.rc-score-input-row { display: flex; gap: 10px; align-items: center; }
.rc-score-input { flex: 1; background: var(--bg); border-radius: 8px; }
.rc-content {
  margin: 10px 0;
  font-size: 15px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  color: var(--text);
}
.rc-photos {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px 10px;
  padding: 8px 4px 2px;
}
/* 数量自适应：1 张单列大图 / 2 张两列 / 4 张 2×2 / 其余三列 */
.rc-photos.n1 { grid-template-columns: 1fr; max-width: 80%; margin: 0 auto; }
.rc-photos.n2 { grid-template-columns: repeat(2, 1fr); max-width: 88%; margin: 0 auto; }
.rc-photos.n4 { grid-template-columns: repeat(2, 1fr); max-width: 88%; margin: 0 auto; }
/* 手账风：每张照片都是一张拍立得，随机轻微倾斜 + 顶部胶带 */
.rc-photo {
  position: relative;
  background: var(--polaroid);
  padding: 7px 7px 15px;
  border-radius: 4px;
  box-shadow: 0 3px 8px rgba(0, 0, 0, 0.14);
}
.rc-photo.pos-0, .rc-photo.pos-4 { transform: rotate(-2.4deg); }
.rc-photo.pos-1, .rc-photo.pos-5 { transform: rotate(1.9deg); }
.rc-photo.pos-2, .rc-photo.pos-6 { transform: rotate(-1deg); }
.rc-photo.pos-3, .rc-photo.pos-7 { transform: rotate(2.7deg); }
.rc-photo.pos-8 { transform: rotate(-1.8deg); }
.rc-photo::before {
  content: '';
  position: absolute;
  top: -10px;
  left: 50%;
  width: 46%;
  height: 15px;
  transform: translateX(-50%) rotate(-3deg);
  background: var(--tape);
  border: 1px solid rgba(0, 0, 0, 0.05);
  border-radius: 2px;
}
.rc-photo-img {
  display: block;
  width: 100%;
  aspect-ratio: 1;
  border-radius: 2px;
  overflow: hidden;
  object-fit: cover;
}
/* 单图默认 4:3 占位，加载后由 inline style 覆盖为原图比例（3:4~4:3） */
.rc-photos.n1 .rc-photo-img { aspect-ratio: 4 / 3; }
.rc-members { margin-top: 8px; font-size: 12px; color: var(--sub); }
.rc-members-label { margin-right: 6px; }
.rc-member {
  display: inline-block;
  background: var(--rose-soft);
  color: var(--rose);
  border-radius: 8px;
  padding: 1px 8px;
  margin: 2px 4px 2px 0;
}
.rc-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px solid var(--line);
}
.rc-reactions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.rc-reaction {
  background: var(--chip);
  border-radius: 10px;
  padding: 2px 8px;
  font-size: 13px;
  cursor: pointer;
}
.rc-reaction.active { background: var(--rose-soft); outline: 1px solid var(--rose); }
.rc-reaction.add { background: transparent; outline: 1px dashed var(--sub); }
.rc-comment-count { color: var(--sub); font-size: 13px; cursor: pointer; }
.rc-actions { display: flex; gap: 14px; color: var(--sub); font-size: 16px; }
.rc-comments {
  margin-top: 10px;
  background: transparent;
  padding: 2px 0 0;
}
/* 便签风评论：淡黄小纸片，轻微歪斜 + 折角 */
.rc-comment {
  position: relative;
  background: var(--note);
  border: 1px solid var(--note-line);
  border-radius: 4px 12px 6px 10px;
  padding: 8px 12px 9px;
  margin-bottom: 9px;
  font-size: 13px;
  line-height: 1.6;
  word-break: break-word;
  transform: rotate(-0.7deg);
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.06);
}
.rc-comment:nth-child(even) { transform: rotate(0.8deg); }
.rc-comment::after {
  content: '';
  position: absolute;
  right: 0;
  bottom: 0;
  border-style: solid;
  border-width: 0 0 12px 12px;
  border-color: transparent transparent var(--card) transparent;
}
.rc-comment-main { color: var(--text); }
.rc-comment-meta { color: var(--sub); font-size: 11px; }
.rc-comment-del { margin-left: 8px; color: var(--sub); }
.rc-comment-input { background: var(--card); border-radius: 10px; margin-top: 4px; }
</style>
