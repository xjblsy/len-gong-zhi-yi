<template>
  <div class="settings page">
    <van-nav-bar title="我的" fixed placeholder />

    <div class="st-profile" @click="showNickname = true">
      <UserAvatar :src="me.avatar_url" :name="me.nickname" :size="64" />
      <div class="st-info">
        <div class="st-name">{{ me.nickname }}</div>
        <div class="st-sub">@{{ me.username }} · 点击修改昵称</div>
      </div>
      <van-icon name="arrow" color="var(--sub)" />
    </div>

    <van-cell-group inset title="账号">
      <van-cell title="更换头像" is-link>
        <van-uploader v-model="avatarList" :max-count="1" :max-size="5 * 1024 * 1024" :after-read="uploadAvatar" @oversize="showToast('头像不能超过 5MB')" />
      </van-cell>
      <van-cell title="修改密码" is-link @click="showPassword = true" />
    </van-cell-group>

    <van-cell-group inset title="糖度工具">
      <van-cell title="人工修正分数" label="全员平权：给某位成员加减糖度（留痕）" is-link @click="showFix = true" />
    </van-cell-group>

    <van-cell-group inset title="站务与数据">
      <van-cell title="暂停注册" :label="regKeyConfigured ? '关闭后新成员暂时无法注册，随时可开' : '注册密钥未配置，注册本就不可用'">
        <template #right-icon>
          <van-switch v-model="regEnabled" size="20" :disabled="!regKeyConfigured" @update:model-value="toggleRegistration" />
        </template>
      </van-cell>
      <van-cell title="暗色模式" label="夜间护眼，糖度更甜">
        <template #right-icon>
          <van-switch v-model="darkMode" size="20" @update:model-value="toggleDark" />
        </template>
      </van-cell>
      <van-cell title="纪念日管理" label="社团成立日、成员生日倒计时" is-link @click="openAnniversaries" />
      <van-cell title="一键导出数据" label="数据库 + 全部照片打包下载" is-link :title-style="exporting ? 'color: var(--sub)' : ''" @click="doExport">
        <template #value>
          <van-loading v-if="exporting" size="16" />
        </template>
      </van-cell>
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

    <van-popup v-model:show="showAnn" position="bottom" round class="st-ann-pop">
      <div class="st-ann-body">
        <h3>纪念日管理</h3>
        <div class="st-ann-form">
          <van-field v-model="annForm.title" placeholder="名称，如：社团成立日" maxlength="100" />
          <div class="st-ann-row">
            <van-field
              readonly
              :model-value="annDateLabel"
              label="日期"
              is-link
              @click="showAnnPicker = true"
            />
            <van-field v-model="annForm.year" type="digit" label="起始年" placeholder="选填" />
          </div>
          <van-button size="small" type="primary" block @click="saveAnniversary">
            {{ editAnnId ? '保存修改' : '添加纪念日' }}
          </van-button>
        </div>
        <div v-if="!annList.length" class="st-ann-empty">还没有纪念日，先加一个吧</div>
        <div v-for="a in annList" :key="a.id" class="st-ann-item" @click="editAnniversary(a)">
          <div class="st-ann-info">
            <div class="st-ann-name">{{ a.title }}</div>
            <div class="st-ann-sub">
              {{ a.month }}月{{ a.day }}日 · {{ a.is_today ? '就是今天！' : `还有 ${a.days_until} 天` }}
              <span v-if="a.years_label" class="st-ann-year">{{ a.years_label }}</span>
            </div>
          </div>
          <van-icon name="delete-o" @click.stop="removeAnniversary(a)" />
        </div>
      </div>
    </van-popup>

    <van-popup v-model:show="showAnnPicker" position="bottom" round>
      <van-date-picker
        v-model="annDateValues"
        type="month-day"
        title="选择日期"
        @confirm="onAnnDateConfirm"
        @cancel="showAnnPicker = false"
      />
    </van-popup>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { showConfirmDialog, showToast } from 'vant'
import { api, downloadFile } from '../api'
import { useAuthStore } from '../stores/auth'
import { useUIStore } from '../stores/ui'
import UserAvatar from '../components/UserAvatar.vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const auth = useAuthStore()
const ui = useUIStore()

const me = ref(auth.user || {})
const avatarList = ref([])
const showNickname = ref(false)
const showPassword = ref(false)
const showFix = ref(false)
const nickname = ref(auth.user?.nickname || '')
const pw = reactive({ old: '', new1: '', new2: '' })
const fix = reactive({ user_id: null, points: '', reason: '' })
const members = ref([])

const darkMode = computed(() => ui.dark)
const regEnabled = ref(true)
const regKeyConfigured = ref(false)
const exporting = ref(false)
const showAnn = ref(false)
const showAnnPicker = ref(false)
const annList = ref([])
const editAnnId = ref(null)
const annForm = reactive({ title: '', date: [], year: '' })
const annDateValues = ref(['01', '01'])

const annDateLabel = computed(() =>
  annForm.date.length ? `${parseInt(annForm.date[0], 10)}月${parseInt(annForm.date[1], 10)}日` : '月-日'
)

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

function toggleDark(v) {
  ui.setDark(v)
}

async function loadRegistration() {
  try {
    const data = await api('/settings/registration')
    regEnabled.value = data.enabled
    regKeyConfigured.value = data.key_configured
  } catch (e) {
    /* 忽略 */
  }
}

async function toggleRegistration(v) {
  try {
    const data = await api('/settings/registration', {
      method: 'PUT',
      body: { value: v ? '1' : '0' }
    })
    regEnabled.value = data.enabled
    showToast(v ? '注册已开启' : '注册已暂停')
  } catch (e) {
    regEnabled.value = !v
    showToast(e.message)
  }
}

async function doExport() {
  if (exporting.value) return
  exporting.value = true
  try {
    await downloadFile('/export', 'jiuyingshe-backup.zip')
    showToast('备份已开始下载')
  } catch (e) {
    showToast(e.message)
  } finally {
    exporting.value = false
  }
}

async function openAnniversaries() {
  showAnn.value = true
  try {
    const data = await api('/anniversaries')
    annList.value = data.items
  } catch (e) {
    showToast(e.message)
  }
}

function editAnniversary(a) {
  editAnnId.value = a.id
  annForm.title = a.title
  annForm.date = [String(a.month).padStart(2, '0'), String(a.day).padStart(2, '0')]
  annForm.year = a.year ? String(a.year) : ''
}

async function saveAnniversary() {
  if (!annForm.title.trim()) return showToast('填个名字吧')
  if (!annForm.date.length) return showToast('选个日期吧')
  const body = {
    title: annForm.title.trim(),
    month: parseInt(annForm.date[0], 10),
    day: parseInt(annForm.date[1], 10),
    year: annForm.year ? parseInt(annForm.year, 10) : null
  }
  try {
    if (editAnnId.value) {
      await api('/anniversaries/' + editAnnId.value, { method: 'PUT', body })
      showToast('已保存')
    } else {
      await api('/anniversaries', { method: 'POST', body })
      showToast('已添加')
    }
    editAnnId.value = null
    annForm.title = ''
    annForm.year = ''
    const data = await api('/anniversaries')
    annList.value = data.items
  } catch (e) {
    showToast(e.message)
  }
}

async function removeAnniversary(a) {
  try {
    await showConfirmDialog({
      title: '删除纪念日？',
      message: a.title,
      confirmButtonText: '删除',
      confirmButtonColor: '#ee0a24'
    })
    await api('/anniversaries/' + a.id, { method: 'DELETE' })
    if (editAnnId.value === a.id) {
      editAnnId.value = null
      annForm.title = ''
      annForm.year = ''
    }
    annList.value = annList.value.filter((x) => x.id !== a.id)
  } catch (e) {
    /* 取消或出错 */
  }
}

function onAnnDateConfirm({ selectedValues }) {
  annForm.date = selectedValues
  showAnnPicker.value = false
}

async function logout() {
  await auth.logout()
  router.replace('/login')
}

onMounted(async () => {
  loadRegistration()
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
  background: var(--card);
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 20px 16px;
  margin-bottom: 12px;
}
.st-info { flex: 1; }
.st-name { font-size: 18px; font-weight: 700; color: var(--text); }
.st-sub { color: var(--sub); font-size: 12px; margin-top: 4px; }
.st-logout { margin: 24px 16px; }
.st-dialog-body { padding: 10px 16px 20px; }
.st-fix-user { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }
.st-member {
  background: var(--chip);
  border-radius: 12px;
  padding: 4px 12px;
  font-size: 13px;
  cursor: pointer;
  color: var(--text);
}
.st-member.selected { background: var(--rose-soft); color: var(--rose); outline: 1px solid var(--rose); }
.st-ann-pop { background: var(--card); }
.st-ann-body { padding: 20px 16px 28px; max-height: 70vh; overflow-y: auto; }
.st-ann-body h3 { margin: 0 0 14px; color: var(--text); }
.st-ann-form { background: var(--bg-soft); border-radius: 10px; padding: 8px; margin-bottom: 12px; }
.st-ann-row { display: flex; gap: 8px; align-items: center; }
.st-ann-row .van-cell { background: transparent; }
.st-ann-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 4px;
  border-bottom: 1px solid var(--line);
  cursor: pointer;
}
.st-ann-info { min-width: 0; }
.st-ann-name { font-size: 14px; color: var(--text); }
.st-ann-sub { font-size: 12px; color: var(--sub); margin-top: 2px; }
.st-ann-year { color: var(--rose); margin-left: 6px; }
.st-ann-empty { color: var(--sub); font-size: 13px; padding: 8px 4px; }
</style>
