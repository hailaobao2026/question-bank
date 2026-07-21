<template>
  <div class="page">
    <section class="notice-hero">
      <div>
        <p class="eyebrow">Hot Articles</p>
        <h2 class="page-title">热点公告</h2>
        <p class="muted">查看最新公告、学习资讯和系统使用说明。</p>
      </div>
      <el-input v-model="keyword" clearable prefix-icon="el-icon-search" placeholder="搜索公告标题" />
    </section>

    <div class="notice-list panel">
      <button v-for="item in filteredList" :key="item.id" class="notice-row" @click="openDetail(item)">
        <span class="dot" />
        <span class="notice-title">{{ item.title }}</span>
        <el-tag v-if="item.recommended === 1" size="mini" type="danger">推荐</el-tag>
        <time>{{ formatDateTime(item.createdAt) }}</time>
      </button>
      <el-empty v-if="!filteredList.length" description="暂无公告" />
    </div>
  </div>
</template>

<script>
import { fetchNotices } from '../../api'
import { formatDateTime } from '../../utils/date'

export default {
  data() {
    return {
      list: [],
      keyword: ''
    }
  },
  computed: {
    filteredList() {
      const keyword = this.keyword.trim()
      if (!keyword) return this.list
      return this.list.filter(item => (item.title || '').includes(keyword))
    }
  },
  created() {
    this.load()
  },
  methods: {
    formatDateTime,
    async load() {
      this.list = await fetchNotices()
    },
    openDetail(item) {
      this.$router.push(`/student/notices/${item.id}`)
    }
  }
}
</script>

<style scoped>
.notice-hero {
  align-items: center;
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.96), rgba(236, 249, 247, 0.96));
  border: 1px solid #dce8f2;
  border-radius: 14px;
  box-shadow: 0 14px 34px rgba(28, 43, 65, 0.08);
  display: grid;
  gap: 18px;
  grid-template-columns: minmax(0, 1fr) minmax(260px, 380px);
  margin-bottom: 18px;
  padding: 24px;
}
.eyebrow {
  color: #168f8a;
  font-size: 12px;
  font-weight: 850;
  letter-spacing: 0.12em;
  margin: 0 0 8px;
  text-transform: uppercase;
}
.notice-list {
  padding: 0;
}
.notice-row {
  align-items: center;
  background: transparent;
  border: 0;
  border-bottom: 1px solid #e8edf3;
  color: #26364a;
  cursor: pointer;
  display: grid;
  font-size: 16px;
  font-weight: 750;
  gap: 12px;
  grid-template-columns: 12px minmax(0, 1fr) auto 190px;
  padding: 18px 22px;
  text-align: left;
  width: 100%;
}
.notice-row:hover {
  background: #f8fbfd;
}
.notice-row:last-child {
  border-bottom: 0;
}
.dot {
  background: #26364a;
  border-radius: 50%;
  height: 6px;
  width: 6px;
}
.notice-title {
  color: #ff555a;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
time {
  color: #5f6f86;
  font-weight: 650;
  text-align: right;
}
@media (max-width: 760px) {
  .notice-hero,
  .notice-row {
    grid-template-columns: 1fr;
  }
  time {
    text-align: left;
  }
}
</style>
