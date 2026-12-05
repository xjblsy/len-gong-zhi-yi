<template>
  <div class="login-page">
    <div class="lp-header">
      <div class="lp-logo">集</div>
      <h1>集英社</h1>
      <p>绝密史料记载处</p>
    </div>

    <van-tabs v-model:active="tab" shrink class="lp-tabs">
      <van-tab title="登录">
        <van-form @submit="doLogin" class="lp-form">
          <van-cell-group inset>
            <van-field v-model="loginForm.username" name="账号" label="账号" placeholder="请输入账号" :rules="[{ required: true, message: '请输入账号' }]" />
            <van-field v-model="loginForm.password" type="password" name="密码" label="密码" placeholder="请输入密码" :rules="[{ required: true, message: '请输入密码' }]" />
          </van-cell-group>
          <div class="lp-submit">
            <van-button round block type="primary" native-type="submit" :loading="loading">登 录</van-button>
          </div>
        </van-form>
      </van-tab>

      <van-tab title="注册">
        <van-form @submit="doRegister" class="lp-form">
          <van-cell-group inset>
            <van-field v-model="regForm.code" name="邀请码" label="邀请码" placeholder="找朋友要一枚邀请码" :rules="[{ required: true, message: '请输入邀请码' }]" />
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
            <van-button round block type="primary" native-type="submit" :loading="loading">加入集英社</van-button>
          </div>
        </van-form>
      </van-tab>
    </van-tabs>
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
const regForm = reactive({ code: '', username: '', password: '', nickname: '' })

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
    fd.append('code', regForm.code.trim())
    fd.append('username', regForm.username.trim())
    fd.append('password', regForm.password)
    fd.append('nickname', regForm.nickname.trim())
    if (avatarList.value[0]?.file) fd.append('avatar', avatarList.value[0].file)
    await auth.register(fd)
    showToast('欢迎加入集英社！')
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
  background: linear-gradient(180deg, #c0392b 0%, #e74c3c 240px, #f7f8fa 240px);
  padding-bottom: 40px;
}
.lp-header {
  text-align: center;
  color: #fff;
  padding: 48px 0 24px;
}
.lp-logo {
  width: 72px;
  height: 72px;
  margin: 0 auto 12px;
  border-radius: 20px;
  background: #fff;
  color: #c0392b;
  font-size: 40px;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
}
.lp-header h1 { margin: 0 0 4px; font-size: 24px; letter-spacing: 6px; }
.lp-header p { margin: 0; opacity: 0.85; font-size: 13px; letter-spacing: 2px; }
.lp-tabs { margin-top: 8px; }
.lp-form { padding: 16px 0; }
.lp-submit { margin: 24px 16px 0; }
</style>
