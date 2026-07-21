<template>
  <div class="page">
    <div class="toolbar">
      <div>
        <h2 class="page-title">公告管理</h2>
        <p class="muted">维护用户端展示的热点公告和富文本文章。</p>
      </div>
      <el-button type="primary" icon="el-icon-plus" @click="open()">新增公告</el-button>
    </div>

    <el-form class="filter-panel" :inline="true" :model="filters">
      <el-form-item label="标题">
        <el-input v-model="filters.title" clearable placeholder="输入公告标题" @input="resetPage" />
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="filters.status" clearable placeholder="全部状态" @change="resetPage">
          <el-option label="展示" :value="1" />
          <el-option label="隐藏" :value="0" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button @click="resetFilters">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table class="panel" :data="list">
      <el-table-column prop="title" label="标题" min-width="260" show-overflow-tooltip />
      <el-table-column label="推荐" width="90">
        <template slot-scope="{ row }">
          <el-tag v-if="row.recommended === 1" type="danger">推荐</el-tag>
          <span v-else class="muted">普通</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template slot-scope="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '展示' : '隐藏' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="sortOrder" label="排序" width="90" />
      <el-table-column label="更新时间" width="180">
        <template slot-scope="{ row }">{{ formatDateTime(row.updatedAt || row.createdAt) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="170" fixed="right">
        <template slot-scope="{ row }">
          <el-button type="text" @click="open(row)">编辑</el-button>
          <el-button type="text" class="danger-text" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination
      class="table-pagination"
      background
      layout="total, sizes, prev, pager, next, jumper"
      :total="total"
      :current-page.sync="page.current"
      :page-size.sync="page.size"
      :page-sizes="[10, 20, 50]"
      @current-change="load"
      @size-change="resetPage"
    />

    <el-dialog :visible.sync="visible" :title="form.id ? '编辑公告' : '新增公告'" width="860px" class="notice-dialog">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="标题" prop="title">
          <el-input v-model="form.title" maxlength="128" show-word-limit placeholder="请输入公告标题" />
        </el-form-item>
        <el-form-item label="内容" prop="content">
          <el-input
            v-model="form.content"
            type="textarea"
            :rows="10"
            placeholder="请输入富文本内容，支持 h2、p、strong、ul、img 等 HTML 标签"
          />
        </el-form-item>
        <el-form-item label="预览">
          <div class="rich-preview rich-content" v-html="form.content || '暂无内容'" />
        </el-form-item>
        <el-form-item label="推荐">
          <el-switch v-model="form.recommended" :active-value="1" :inactive-value="0" active-text="推荐" inactive-text="普通" />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.status" :active-value="1" :inactive-value="0" active-text="展示" inactive-text="隐藏" />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="form.sortOrder" :min="0" :max="9999" />
        </el-form-item>
      </el-form>
      <span slot="footer">
        <el-button @click="visible=false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import { deleteAdminNotice, fetchAdminNotices, saveAdminNotice } from '../../api'
import { formatDateTime } from '../../utils/date'

export default {
  data() {
    return {
      list: [],
      total: 0,
      visible: false,
      form: {},
      filters: { title: '', status: '' },
      page: { current: 1, size: 10 },
      rules: {
        title: [
          { required: true, message: '请输入公告标题', trigger: 'blur' },
          { max: 128, message: '标题不能超过 128 个字符', trigger: 'blur' }
        ],
        content: [{ required: true, message: '请输入公告内容', trigger: 'blur' }]
      }
    }
  },
  created() {
    this.load()
  },
  methods: {
    formatDateTime,
    async load() {
      const result = await fetchAdminNotices({ ...this.filters, current: this.page.current, size: this.page.size })
      this.list = result.records || []
      this.total = result.total || 0
      this.page.current = result.current || 1
    },
    resetPage() {
      this.page.current = 1
      this.load()
    },
    resetFilters() {
      this.filters = { title: '', status: '' }
      this.resetPage()
    },
    open(row = {}) {
      this.form = { recommended: 0, status: 1, sortOrder: 0, ...row }
      this.visible = true
      this.$nextTick(() => this.$refs.formRef && this.$refs.formRef.clearValidate())
    },
    async save() {
      await this.$refs.formRef.validate()
      await saveAdminNotice(this.form)
      this.$message.success('公告已保存')
      this.visible = false
      this.load()
    },
    async remove(row) {
      await this.$confirm(`确认删除公告「${row.title}」？`, '删除确认')
      await deleteAdminNotice(row.id)
      this.$message.success('公告已删除')
      this.load()
    }
  }
}
</script>

<style scoped>
.danger-text {
  color: #f56c6c;
}
.notice-dialog /deep/ .el-dialog__body {
  padding-top: 10px;
}
.rich-preview {
  background: #f8fbfd;
  border: 1px solid #dde7f1;
  border-radius: 8px;
  color: #26364a;
  line-height: 1.8;
  max-height: 220px;
  overflow: auto;
  padding: 16px;
}
</style>
