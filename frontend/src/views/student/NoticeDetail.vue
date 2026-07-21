<template>
  <div class="page">
    <el-button icon="el-icon-arrow-left" @click="$router.back()">返回公告列表</el-button>
    <article v-if="notice" class="notice-detail panel">
      <div class="detail-head">
        <el-tag v-if="notice.recommended === 1" type="danger">推荐</el-tag>
        <h1>{{ notice.title }}</h1>
        <p class="muted">发布时间：{{ formatDateTime(notice.createdAt) }}</p>
      </div>
      <div class="article-content rich-content" v-html="notice.content" />
    </article>
  </div>
</template>

<script>
import { fetchNoticeDetail } from '../../api'
import { formatDateTime } from '../../utils/date'

export default {
  data() {
    return {
      notice: null
    }
  },
  async created() {
    this.notice = await fetchNoticeDetail(this.$route.params.id)
  },
  methods: {
    formatDateTime
  }
}
</script>

<style scoped>
.notice-detail {
  margin-top: 16px;
  padding: 30px;
}
.detail-head {
  border-bottom: 1px solid #e8edf3;
  margin-bottom: 22px;
  padding-bottom: 18px;
}
.detail-head h1 {
  color: #172033;
  font-size: 30px;
  line-height: 1.35;
  margin: 12px 0;
}
.article-content {
  color: #26364a;
  font-size: 16px;
  line-height: 1.9;
}
.article-content /deep/ img {
  border-radius: 8px;
  display: block;
  height: auto;
  margin: 16px 0;
  max-width: 100%;
}
</style>
