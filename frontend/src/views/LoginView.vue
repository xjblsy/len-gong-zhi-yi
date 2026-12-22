<template>
  <div class="login-page">
    <div class="lp-header">
      <div class="lp-logo">九一</div>
      <h1>九一集英社</h1>
      <p>绝密史料记载处 · 仅限好友</p>
    </div>

    <div class="lp-card">
      <van-tabs v-model:active="tab" shrink class="lp-tabs">
        <van-tab title="登录">
          <van-form @submit="doLogin" class="lp-form">
            <van-cell-group inset>
              <van-field v-model="loginForm.username" name="账号" label="账号" placeholder="请输入账号" :rules="[{ required: true, message: '请输入账号' }]" />
              <van-field v-model="loginForm.password" type="password" name="密码" label="密码" placeholder="请输入密码" :rules="[{ required: true, message: '请输入密码' }]" />
            </van-cell-group>
            <div class="lp-submit">
              <van-button round block class="lp-btn" native-type="submit" :loading="loading">登 录</van-button>
            </div>
          </van-form>
        </van-tab>

        <van-tab title="注册">
          <van-form @submit="doRegister" class="lp-form">
            <van-cell-group inset>
              <van-field v-model="regForm.key" name="注册密钥" label="密钥" placeholder="社长发给你的注册密钥" :rules="[{ required: true, message: '请输入注册密钥' }]" />
              <van-field v-model="regForm.username" name="账号" label="账号" placeholder="登录用，2-50 位" :rules="[{ required: true, message: '请输入账号' }]" />
              <van-field v-model="regForm.password" type="password" name="密码" label="密码" placeholder="至少 6 位" :rules="[{ required: true, message: '请输入密码' }]" />
              <van-field v-model="regForm.nickname" name="昵称" label="昵称" placeholder="社里怎么称呼你" :rules="[{ required: true, message: '请输入昵称' }]" />
              <van-field name="头像" label="头像">
                <template #input>
                  <van-uploader v-model="avatarList" :max-count="1" :max-size="5 * 1024 * 1024" @oversize="showToast('头像不能超过 5MB')" />
                </template>
              </van-field>
            </van-cell-group>
            <div class="lp-submit">
              <van-button round block class="lp-btn" native-type="submit" :loading="loading">加入九一集英社</van-button>
            </div>
          </van-form>
        </van-tab>
      </van-tabs>
    </div>

    <div class="lp-footer">没有密钥？找社长要一枚再进来～</div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { showToast } from 'vant'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()

const tab = ref(0)
const loading = ref(false)
const avatarList = ref([])

const loginForm = reactive({ username: '', password: '' })
const regForm = reactive({ key: '', username: '', password: '', nickname: '' })

async function doLogin() {
  loading.value = true
  try {
    await auth.login(loginForm.username, loginForm.password)
    router.replace('/')
  } catch (e) {
    showToast(e.message)
  } finally {
    loading.value = false
  }
}

async function doRegister() {
  loading.value = true
  try {
    const fd = new FormData()
    fd.append('key', regForm.key.trim())
    fd.append('username', regForm.username.trim())
    fd.append('password', regForm.password)
    fd.append('nickname', regForm.nickname.trim())
    if (avatarList.value[0]?.file) fd.append('avatar', avatarList.value[0].file)
    await auth.register(fd)
    showToast('欢迎加入九一集英社！')
    router.replace('/')
  } catch (e) {
    showToast(e.message)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  background: linear-gradient(180deg, #f77062 0%, #fe5196 300px, #fdf4f6 300px);
  padding-bottom: 40px;
}
.lp-header {
  text-align: center;
  color: #fff;
  padding: 56px 0 28px;
}
.lp-logo {
  width: 76px;
  height: 76px;
  margin: 0 auto 14px;
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.95);
  color: #eb5a77;
  font-size: 30px;
  font-weight: 800;
  letter-spacing: 2px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 20px rgba(235, 90, 119, 0.35);
}
.lp-header h1 { margin: 0 0 6px; font-size: 25px; letter-spacing: 4px; font-weight: 700; }
.lp-header p { margin: 0; opacity: 0.9; font-size: 13px; letter-spacing: 2px; }
.lp-card {
  background: #fff;
  border-radius: 20px 20px 0 0;
  min-height: calc(100vh - 300px);
  padding: 4px 0 24px;
}
.lp-tabs :deep(.van-tabs__nav) { background: transparent; }
.lp-tabs :deep(.van-tab) { font-size: 16px; }
.lp-form { padding: 16px 0; }
.lp-submit { margin: 28px 16px 0; }
.lp-btn {
  background: linear-gradient(135deg, #f77062, #fe5196);
  border: none;
  box-shadow: 0 6px 16px rgba(235, 90, 119, 0.35);
  font-size: 16px;
  letter-spacing: 2px;
}
.lp-footer {
  text-align: center;
  color: #c8a0ac;
  font-size: 12px;
  margin-top: 20px;
}
</style>
