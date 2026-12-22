<template>
  <van-config-provider :theme-vars="themeVars">
    <router-view v-slot="{ Component }">
      <keep-alive :include="['TimelineView', 'RankingsView', 'MembersView']">
        <component :is="Component" />
      </keep-alive>
    </router-view>
    <van-tabbar v-if="showTabbar" route placeholder safe-area-inset-bottom>
      <van-tabbar-item replace to="/" icon="records">动态</van-tabbar-item>
      <van-tabbar-item replace to="/rankings" icon="chart-trending-o">榜单</van-tabbar-item>
      <van-tabbar-item replace to="/members" icon="friends-o">成员</van-tabbar-item>
      <van-tabbar-item replace to="/settings" icon="setting-o">我的</van-tabbar-item>
    </van-tabbar>
  </van-config-provider>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const showTabbar = computed(() => route.meta.auth && !['/publish'].includes(route.path))

// 全局主题：甜系玫瑰色（糖度主题）
const themeVars = {
  primaryColor: '#eb5a77',
  tabbarItemActiveColor: '#eb5a77',
  tabsBottomBarColor: '#eb5a77',
  buttonPrimaryBackground: '#eb5a77',
  buttonPrimaryBorderColor: '#eb5a77',
  navBarTitleFontSize: '17px',
  tagDangerColor: '#eb5a77',
  tagDangerBackground: '#fff0f3'
}
</script>

<style>
body {
  background: #f6f7fb;
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif;
  -webkit-font-smoothing: antialiased;
}
.page {
  padding-bottom: 70px;
}
</style>
