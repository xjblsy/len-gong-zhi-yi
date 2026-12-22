<template>
  <van-config-provider :theme="ui.dark ? 'dark' : 'light'" :theme-vars="themeVars">
    <router-view v-slot="{ Component }">
      <keep-alive :include="['TimelineView', 'RankingsView', 'MembersView', 'PhotoGalleryView']">
        <component :is="Component" />
      </keep-alive>
    </router-view>
    <van-tabbar v-if="showTabbar" route placeholder safe-area-inset-bottom>
      <van-tabbar-item replace to="/" icon="records">动态</van-tabbar-item>
      <van-tabbar-item replace to="/gallery" icon="photo-o">相册</van-tabbar-item>
      <van-tabbar-item replace to="/rankings" icon="chart-trending-o">榜单</van-tabbar-item>
      <van-tabbar-item replace to="/members" icon="friends-o">成员</van-tabbar-item>
      <van-tabbar-item replace to="/settings" icon="setting-o">我的</van-tabbar-item>
    </van-tabbar>
  </van-config-provider>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useUIStore } from './stores/ui'

const route = useRoute()
const ui = useUIStore()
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
/* 设计令牌：亮/暗两套，全部视图统一从这里取色 */
:root {
  --bg: #f6f7fb;
  --bg-soft: #f2f3f5;
  --card: #ffffff;
  --text: #323233;
  --sub: #969799;
  --line: #f2f3f5;
  --chip: #f2f3f5;
  --rose-soft: #fff0f3;
  --rose: #eb5a77;
}
[data-theme='dark'] {
  --bg: #17171a;
  --bg-soft: #1f1f23;
  --card: #232326;
  --text: #f0f0f2;
  --sub: #8a8a90;
  --line: #333337;
  --chip: #35353a;
  --rose-soft: #3b2b31;
  --rose: #ff7d98;
}
body {
  background: var(--bg);
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif;
  -webkit-font-smoothing: antialiased;
  color: var(--text);
}
.page {
  padding-bottom: 70px;
}
</style>
