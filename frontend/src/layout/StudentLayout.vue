<template>
  <el-container class="shell">
    <el-header class="student-topbar">
      <div class="brand">
        <span class="brand-mark">题</span>
        <strong>智能题库</strong>
      </div>
      <QuestionBankSwitcher class="desktop-bank" />
      <el-menu router mode="horizontal" class="desktop-nav" :default-active="$route.path" active-text-color="#1f8f8a">
        <el-menu-item v-for="item in visibleStudentMenus" :key="item.path" :index="item.path">
          <span class="student-nav-label">{{ item.name }}<sup v-if="isTaskMenu(item) && examTaskUnreadCount" class="task-unread-badge">{{ unreadText }}</sup></span>
        </el-menu-item>
      </el-menu>
      <button class="mobile-menu-button" type="button" @click="mobileMenuVisible = true">
        <i class="el-icon-menu" />
      </button>
      <UserMenu />
    </el-header>
    <el-main>
      <router-view />
    </el-main>
    <el-drawer
      :visible.sync="mobileMenuVisible"
      direction="ltr"
      size="286px"
      custom-class="mobile-student-drawer"
      append-to-body>
      <div slot="title" class="drawer-title">
        <span class="brand-mark">题</span>
        <strong>智能题库</strong>
      </div>
      <div class="mobile-bank-wrap">
        <QuestionBankSwitcher />
      </div>
      <el-menu router :default-active="$route.path" @select="mobileMenuVisible = false">
        <el-menu-item v-for="item in visibleStudentMenus" :key="item.path" :index="item.path">
          <i :class="item.icon || 'el-icon-menu'" />
          <span class="student-nav-label">{{ item.name }}<sup v-if="isTaskMenu(item) && examTaskUnreadCount" class="task-unread-badge task-unread-badge--mobile">{{ unreadText }}</sup></span>
        </el-menu-item>
      </el-menu>
    </el-drawer>
  </el-container>
</template>

<script>
import UserMenu from '../components/UserMenu.vue'
import QuestionBankSwitcher from '../components/QuestionBankSwitcher.vue'
import { fetchMyExamTasks, fetchMyMenus, fetchMyPermissions } from '../api'

export default {
  components: {
    QuestionBankSwitcher,
    UserMenu
  },
  data() {
    return {
      studentMenus: [],
      examTaskUnreadCount: 0,
      mobileMenuVisible: false
    }
  },
  computed: {
    visibleStudentMenus() {
      return (this.studentMenus.length ? this.studentMenus : this.defaultStudentMenus()).filter(item => item.menuKind !== 'BUTTON' && item.path)
    },
    unreadText() {
      return this.examTaskUnreadCount > 99 ? '99+' : String(this.examTaskUnreadCount)
    }
  },
  watch: {
    '$route.path'() {
      this.loadTaskUnread()
    }
  },
  created() {
    this.loadWorkspace()
  },
  methods: {
    async loadWorkspace() {
      try {
        const permissions = await fetchMyPermissions()
        this.$store.commit('updateUser', {
          permissionCodes: permissions.permissionCodes || permissions.codes || [],
          adminWorkspace: !!permissions.adminWorkspace,
          studentWorkspace: !!permissions.studentWorkspace
        })
      } catch (e) {
        // 菜单接口仍会按后端权限过滤，权限刷新失败不阻断当前页面。
      }
      await this.loadMenus()
      await this.loadTaskUnread()
    },
    async loadMenus() {
      try {
        const result = await fetchMyMenus('STUDENT')
        this.studentMenus = Array.isArray(result) ? result : []
      } catch (e) {
        this.studentMenus = []
      }
    },
    async loadTaskUnread() {
      if (!this.visibleStudentMenus.some(this.isTaskMenu)) {
        this.examTaskUnreadCount = 0
        return
      }
      try {
        const tasks = await fetchMyExamTasks()
        this.examTaskUnreadCount = (Array.isArray(tasks) ? tasks : []).filter(item => item.unread).length
      } catch (e) {
        this.examTaskUnreadCount = 0
      }
    },
    isTaskMenu(item) {
      return item && item.path === '/student/tasks'
    },
    defaultStudentMenus() {
      return [
        { name: '首页', path: '/student', icon: 'el-icon-house', menuKind: 'MENU' },
        { name: '章节练习', path: '/student/practice', icon: 'el-icon-edit-outline', menuKind: 'MENU' },
        { name: '模拟考试', path: '/student/exam', icon: 'el-icon-document-checked', menuKind: 'MENU' },
        { name: '考试任务', path: '/student/tasks', icon: 'el-icon-alarm-clock', menuKind: 'MENU' },
        { name: '错题本', path: '/student/wrong-book', icon: 'el-icon-warning-outline', menuKind: 'MENU' },
        { name: '智能推荐', path: '/student/recommendation', icon: 'el-icon-magic-stick', menuKind: 'MENU' },
        { name: '成绩分析', path: '/student/statistics', icon: 'el-icon-data-line', menuKind: 'MENU' },
        { name: '热点公告', path: '/student/notices', icon: 'el-icon-news', menuKind: 'MENU' }
      ]
    }
  }
}
</script>

<style scoped>
.shell {
  min-height: 100vh;
}
.student-topbar {
  height: auto !important;
  align-items: center;
  background: rgba(255, 255, 255, 0.86);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid rgba(221, 231, 241, 0.86);
  box-shadow: 0 8px 26px rgba(28, 43, 65, 0.04);
  display: flex;
  gap: 18px;
  flex-wrap: wrap;
  min-height: 70px;
  padding: 0 28px;
}
.brand {
  align-items: center;
  color: #142033;
  display: flex;
  font-size: 20px;
  font-weight: 800;
  gap: 10px;
  margin-right: 4px;
}
.brand-mark {
  align-items: center;
  background: linear-gradient(135deg, #168f8a, #3b82f6);
  border-radius: 11px;
  box-shadow: 0 10px 18px rgba(22, 143, 138, 0.20);
  color: #fff;
  display: inline-flex;
  font-weight: 800;
  height: 36px;
  justify-content: center;
  width: 36px;
}
.student-topbar /deep/ .el-menu.el-menu--horizontal {
  background: transparent;
  border-bottom: 0;
}
.student-topbar /deep/ .el-menu--horizontal > .el-menu-item {
  border-bottom: 0;
  border-radius: 999px;
  color: #667085;
  font-weight: 750;
  height: 38px;
  line-height: 38px;
  margin: 0 2px;
  padding: 0 14px;
}
.student-topbar /deep/ .el-menu--horizontal > .el-menu-item.is-active {
  background: #e9f7f5;
  color: #168f8a !important;
}
.student-topbar /deep/ .el-menu--horizontal > .el-menu-item:hover {
  background: #f3f8fb;
}
.student-nav-label {
  align-items: center;
  display: inline-flex;
  position: relative;
}
.task-unread-badge {
  align-items: center;
  background: #f15b64;
  border: 2px solid #fff;
  border-radius: 9px;
  color: #fff;
  display: inline-flex;
  font-size: 10px;
  font-style: normal;
  font-weight: 700;
  height: 16px;
  justify-content: center;
  min-width: 16px;
  padding: 0 3px;
  position: absolute;
  right: -14px;
  top: -7px;
}
.task-unread-badge--mobile {
  margin-left: 8px;
  position: static;
}
.student-topbar .user-menu {
  margin-left: auto;
}
.mobile-menu-button {
  align-items: center;
  background: #fff;
  border: 1px solid #dce6f0;
  border-radius: 10px;
  color: #536070;
  cursor: pointer;
  display: none;
  height: 38px;
  justify-content: center;
  margin-left: auto;
  width: 38px;
}
.drawer-title {
  align-items: center;
  color: #142033;
  display: flex;
  font-weight: 800;
  gap: 10px;
}
.mobile-bank-wrap {
  border-bottom: 1px solid #e8edf3;
  margin-bottom: 8px;
  padding: 0 8px 14px;
}

@media (max-width: 960px) {
  .student-topbar {
    align-items: center;
    flex-direction: row;
    gap: 10px;
    min-height: 64px;
    padding: 10px 14px;
  }

  .desktop-bank,
  .desktop-nav {
    display: none;
  }

  .mobile-menu-button {
    display: inline-flex;
  }

  .student-topbar .user-menu {
    margin-left: 0;
  }

  .brand {
    min-width: 0;
  }

  .brand strong {
    font-size: 18px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}
</style>

<style>
.mobile-student-drawer .el-drawer__body {
  padding: 0 12px 18px;
}
.mobile-student-drawer .el-menu {
  border-right: 0;
}
.mobile-student-drawer .el-menu-item {
  border-radius: 10px;
  font-weight: 700;
  margin: 4px 0;
}
.mobile-student-drawer .el-menu-item.is-active {
  background: #e9f7f5;
  color: #168f8a;
}
.mobile-student-drawer .bank-entry {
  width: 100%;
}
</style>
