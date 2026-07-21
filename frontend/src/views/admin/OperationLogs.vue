<template>
  <div class="page">
    <div class="toolbar">
      <div>
        <h2 class="page-title">操作日志</h2>
        <p class="muted">查看用户在系统中的访问、提交、编辑和删除记录。</p>
      </div>
      <el-button icon="el-icon-refresh" @click="load">刷新</el-button>
    </div>
    <el-form class="filter-panel filter-panel--single-line" :inline="true" :model="filters">
      <el-form-item label="用户名">
        <el-input v-model="filters.username" clearable placeholder="输入用户名" @keyup.enter.native="search" />
      </el-form-item>
      <el-form-item label="模块">
        <el-input v-model="filters.module" clearable placeholder="输入模块名称" @keyup.enter.native="search" />
      </el-form-item>
      <el-form-item label="方法">
        <el-select v-model="filters.method" clearable placeholder="全部方法">
          <el-option label="GET" value="GET" />
          <el-option label="POST" value="POST" />
          <el-option label="PUT" value="PUT" />
          <el-option label="DELETE" value="DELETE" />
        </el-select>
      </el-form-item>
      <el-form-item label="结果">
        <el-select v-model="filters.success" clearable placeholder="全部结果">
          <el-option label="成功" :value="1" />
          <el-option label="失败" :value="0" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="el-icon-search" @click="search">搜索</el-button>
        <el-button @click="resetFilters">重置</el-button>
      </el-form-item>
    </el-form>
    <el-table class="panel" :data="list" v-loading="loading">
      <el-table-column prop="username" label="用户" width="130" />
      <el-table-column prop="roleCode" label="角色" width="120" />
      <el-table-column prop="module" label="模块" width="130" />
      <el-table-column prop="action" label="操作" width="110" />
      <el-table-column prop="method" label="方法" width="90" />
      <el-table-column prop="uri" label="接口" min-width="220" show-overflow-tooltip />
      <el-table-column label="结果" width="90">
        <template slot-scope="{ row }">
          <el-tag :type="row.success === 1 ? 'success' : 'danger'">{{ row.success === 1 ? '成功' : '失败' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="耗时" width="100">
        <template slot-scope="{ row }">{{ row.durationMs || 0 }}ms</template>
      </el-table-column>
      <el-table-column label="IP" width="140" prop="ip" />
      <el-table-column label="时间" width="170">
        <template slot-scope="{ row }">{{ formatDate(row.createdAt) }}</template>
      </el-table-column>
    </el-table>
    <el-pagination
      class="table-pagination"
      background
      layout="total, sizes, prev, pager, next, jumper"
      :total="total"
      :current-page.sync="page.current"
      :page-size.sync="page.size"
      :page-sizes="[10, 20, 50, 100]"
      @current-change="load"
      @size-change="handleSizeChange"
    />
  </div>
</template>

<script>
import { fetchOperationLogs } from '../../api'
import { formatDateTime } from '../../utils/date'

export default {
  data() {
    return {
      loading: false,
      list: [],
      filters: { username: '', module: '', method: '', success: '' },
      page: { current: 1, size: 10 },
      total: 0
    }
  },
  created() {
    this.load()
  },
  methods: {
    async load() {
      this.loading = true
      try {
        const result = await fetchOperationLogs({
          username: this.filters.username || undefined,
          module: this.filters.module || undefined,
          method: this.filters.method || undefined,
          success: this.filters.success === '' ? undefined : this.filters.success,
          current: this.page.current,
          size: this.page.size
        })
        this.list = result.records || []
        this.total = result.total || 0
        this.page.current = result.current || this.page.current
        this.page.size = result.size || this.page.size
      } finally {
        this.loading = false
      }
    },
    search() {
      this.page.current = 1
      this.load()
    },
    handleSizeChange() {
      this.page.current = 1
      this.load()
    },
    resetPage() {
      this.page.current = 1
    },
    resetFilters() {
      this.filters = { username: '', module: '', method: '', success: '' }
      this.search()
    },
    formatDate(value) {
      return formatDateTime(value)
    }
  }
}
</script>
