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
  /* 手账风：拍立得相纸 / 胶带 / 便签 */
  --polaroid: #fffdf8;
  --tape: rgba(238, 205, 150, 0.6);
  --note: #fff9d8;
  --note-line: #eee2a0;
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
  --polaroid: #2e2f34;
  --tape: rgba(120, 104, 66, 0.55);
  --note: #37351d;
  --note-line: #4f4b28;
}
body {
  background: var(--bg);
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif;
  -webkit-font-smoothing: antialiased;
  color: var(--text);
}
/* 纸张颗粒感：整页轻铺一层噪点纹理（手账质感） */
body::before {
  content: '';
  position: fixed;
  inset: 0;
  z-index: 9999;
  pointer-events: none;
  opacity: 0.035;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.8' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='160' height='160' filter='url(%23n)'/%3E%3C/svg%3E");
}
[data-theme='dark'] body::before { opacity: 0.055; }
.page {
  padding-bottom: 70px;
}
</style>
