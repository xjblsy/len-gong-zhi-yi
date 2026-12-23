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
      <div class="rc-points" v-if="record.points > 0">+{{ record.points }}</div>
    </div>

    <div class="rc-content">{{ record.content }}</div>

    <div class="rc-photos" v-if="record.photos?.length">
      <div
        v-for="(p, i) in record.photos"
        :key="p.id"
        class="rc-photo"
        :class="'pos-' + Math.min(i, 8)"
        @click="preview(i)"
      >
        <van-image lazy-load fit="cover" :src="p.thumb_url" class="rc-photo-img" />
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
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { showConfirmDialog, showImagePreview, showToast } from 'vant'
import { api, fmtTime } from '../api'
import UserAvatar from './UserAvatar.vue'

const props = defineProps({ record: { type: Object, required: true } })
const emit = defineEmits(['delete', 'edit', 'refresh'])

const showComments = ref(false)
const commentText = ref('')
const comments = ref([])
const activeEmoji = ref('❤️')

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
}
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
  width: 100%;
  aspect-ratio: 1;
  border-radius: 2px;
  overflow: hidden;
}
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
