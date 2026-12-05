<template>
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
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const showTabbar = computed(() => route.meta.auth && !['/publish'].includes(route.path))
</script>

<style>
body {
  background: #f7f8fa;
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif;
}
.page {
  padding-bottom: 70px;
}
</style>
