<template>
  <div class="settings page">
    <van-nav-bar title="我的" fixed placeholder />

    <div class="st-profile" @click="showNickname = true">
      <UserAvatar :src="me.avatar_url" :name="me.nickname" :size="64" />
      <div class="st-info">
        <div class="st-name">{{ me.nickname }}</div>
        <div class="st-sub">@{{ me.username }} · 点击修改昵称</div>
      </div>
      <van-icon name="arrow" color="#c8c9cc" />
    </div>

    <van-cell-group inset title="邀请新成员">
      <van-cell title="生成邀请码" label="邀请码发给朋友，凭码注册即可入社" is-link @click="generateInvites" />
      <van-cell v-if="inviteCodes.length" :title="'最新邀请码（' + inviteCodes.length + ' 枚）'">
        <template #label>
          <div v-for="c in inviteCodes" :key="c" class="st-code" @click="copyCode(c)">{{ c }}</div>
        </template>
      </van-cell>
    </van-cell-group>

    <van-cell-group inset title="账号">
      <van-cell title="更换头像" is-link>
        <van-uploader v-model="avatarList" :max-count="1" :max-size="5 * 1024 * 1024" :after-read="uploadAvatar" @oversize="showToast('头像不能超过 5MB')" />
      </van-cell>
      <van-cell title="修改密码" is-link @click="showPassword = true" />
    </van-cell-group>

    <van-cell-group inset title="糖度工具">
      <van-cell title="人工修正分数" label="全员平权：给某位成员加减糖度（留痕）" is-link @click="showFix = true" />
    </van-cell-group>

    <div class="st-logout">
      <van-button round block plain type="danger" @click="logout">退出登录</van-button>
    </div>

    <van-dialog v-model:show="showNickname" title="修改昵称" show-cancel-button @confirm="saveNickname">
      <van-field v-model="nickname" placeholder="新昵称" maxlength="50" />
    </van-dialog>

    <van-dialog v-model:show="showPassword" title="修改密码" show-cancel-button @confirm="savePassword">
      <div class="st-dialog-body">
        <van-field v-model="pw.old" type="password" label="原密码" placeholder="请输入原密码" />
        <van-field v-model="pw.new1" type="password" label="新密码" placeholder="至少 6 位" />
        <van-field v-model="pw.new2" type="password" label="确认" placeholder="再输一遍" />
      </div>
    </van-dialog>

    <van-dialog v-model:show="showFix" title="人工修正分数" show-cancel-button @confirm="submitFix">
      <div class="st-dialog-body">
        <div class="st-fix-user">
          <span
            v-for="m in members"
            :key="m.id"
            class="st-member"
            :class="{ selected: fix.user_id === m.id }"
            @click="fix.user_id = m.id"
          >
            {{ m.display_name || m.nickname }}
          </span>
        </div>
        <van-field v-model="fix.points" type="number" label="分值" placeholder="正数加分，负数扣分（-999~999）" />
        <van-field v-model="fix.reason" label="理由" placeholder="留个说明，方便大家查账" />
      </div>
    </van-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { showToast } from 'vant'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import UserAvatar from '../components/UserAvatar.vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const auth = useAuthStore()

const me = ref(auth.user || {})
const inviteCodes = ref([])
const avatarList = ref([])
const showNickname = ref(false)
const showPassword = ref(false)
const showFix = ref(false)
const nickname = ref(auth.user?.nickname || '')
const pw = reactive({ old: '', new1: '', new2: '' })
const fix = reactive({ user_id: null, points: '', reason: '' })
const members = ref([])

async function generateInvites() {
  try {
    const data = await api('/invites', { method: 'POST', body: { count: 3, expires_days: 7 } })
    inviteCodes.value = data.codes
    showToast('已生成 3 枚邀请码')
  } catch (e) {
    showToast(e.message)
  }
}

function copyCode(c) {
  if (navigator.clipboard) navigator.clipboard.writeText(c).then(() => showToast('已复制'))
  else showToast(c)
}

async function uploadAvatar(item) {
  try {
    const fd = new FormData()
    fd.append('avatar', item.file)
    const data = await api('/auth/avatar', { method: 'POST', form: fd })
    auth.user = data
    me.value = data
    localStorage.setItem('user', JSON.stringify(data))
    showToast('头像已更新')
    avatarList.value = []
  } catch (e) {
    showToast(e.message)
  }
}

async function saveNickname() {
  try {
    const data = await api('/auth/profile', { method: 'PUT', body: { nickname: nickname.value.trim() } })
    auth.user = data
    me.value = data
    localStorage.setItem('user', JSON.stringify(data))
    showToast('昵称已更新')
  } catch (e) {
    showToast(e.message)
  }
}

async function savePassword() {
  if (pw.new1 !== pw.new2) return showToast('两次输入不一致')
  try {
    await api('/auth/password', {
      method: 'POST',
      body: { old_password: pw.old, new_password: pw.new1 }
    })
    showToast('密码已修改')
    pw.old = pw.new1 = pw.new2 = ''
  } catch (e) {
    showToast(e.message)
  }
}

async function submitFix() {
  const pts = parseInt(fix.points, 10)
  if (!fix.user_id || !pts || pts === 0) return showToast('请选择成员并填写非零分值')
  try {
    await api('/fixes', {
      method: 'POST',
      body: { user_id: fix.user_id, points: pts, reason: fix.reason || null }
    })
    showToast('已修正')
    fix.user_id = null
    fix.points = ''
    fix.reason = ''
  } catch (e) {
    showToast(e.message)
  }
}

async function logout() {
  await auth.logout()
  router.replace('/login')
}

onMounted(async () => {
  try {
    const data = await api('/members')
    members.value = data.items
  } catch (e) {
    /* 忽略 */
  }
})
</script>

<style scoped>
.st-profile {
  background: #fff;
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 20px 16px;
  margin-bottom: 12px;
}
.st-info { flex: 1; }
.st-name { font-size: 18px; font-weight: 700; }
.st-sub { color: #969799; font-size: 12px; margin-top: 4px; }
.st-code {
  background: #f2f3f5;
  border-radius: 6px;
  padding: 4px 10px;
  margin: 4px 0;
  font-family: monospace;
  font-size: 13px;
  display: inline-block;
  margin-right: 6px;
}
.st-logout { margin: 24px 16px; }
.st-dialog-body { padding: 10px 16px 20px; }
.st-fix-user { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }
.st-member {
  background: #f2f3f5;
  border-radius: 12px;
  padding: 4px 12px;
  font-size: 13px;
  cursor: pointer;
}
.st-member.selected { background: #ffeef0; color: #ee0a24; outline: 1px solid #ee0a24; }
</style>
