<template>
  <el-container class="shell admin-shell" :class="{ collapsed: sideCollapsed }">
    <el-aside v-if="!isMobile" :width="asideWidth" class="side" :class="{ collapsed: sideCollapsed }">
      <div class="brand">
        <span class="brand-mark">题</span>
        <div class="brand-copy">
          <strong>智能题库</strong>
          <small>Question Bank</small>
        </div>
      </div>
      <el-menu
        router
        :default-active="$route.path"
        :collapse="sideCollapsed"
        :collapse-transition="false"
        background-color="transparent"
        text-color="#536070"
        active-text-color="#168f8a">
        <template v-for="item in adminMenuTree">
          <el-submenu
            v-if="item.children && item.children.length"
            :key="item.id || item.name"
            :index="item.path || `menu-${item.id}`"
            popper-class="admin-collapsed-menu-popper">
            <template slot="title">
              <i :class="item.icon || 'el-icon-folder'" />
              <span class="menu-text">{{ item.name }}</span>
            </template>
            <el-menu-item v-for="child in item.children" :key="child.path" :index="child.path">
              <i :class="child.icon || 'el-icon-menu'" />
              <span class="menu-text">{{ child.name }}</span>
            </el-menu-item>
          </el-submenu>
          <el-menu-item v-else :key="item.path" :index="item.path">
            <i :class="item.icon || 'el-icon-menu'" />
            <span class="menu-text">{{ item.name }}</span>
          </el-menu-item>
        </template>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="topbar">
        <button class="admin-nav-button" type="button" @click="handleNavButtonClick">
          <i :class="navButtonIcon" />
        </button>
        <div>
          <strong>管理后台</strong>
          <span>题库、试卷、用户统一配置</span>
        </div>
        <UserMenu />
      </el-header>
      <el-main>
        <router-view />
      </el-main>
    </el-container>
    <el-drawer
      :visible.sync="mobileMenuVisible"
      direction="ltr"
      size="280px"
      custom-class="mobile-admin-drawer"
      append-to-body>
      <div slot="title" class="drawer-title">
        <span class="brand-mark">题</span>
        <strong>智能题库</strong>
      </div>
      <el-menu router :default-active="$route.path" @select="mobileMenuVisible = false">
        <template v-for="item in adminMenuTree">
          <el-submenu v-if="item.children && item.children.length" :key="item.id || item.name" :index="item.path || `menu-${item.id}`">
            <template slot="title"><i :class="item.icon || 'el-icon-folder'" />{{ item.name }}</template>
            <el-menu-item v-for="child in item.children" :key="child.path" :index="child.path">
              <i :class="child.icon || 'el-icon-menu'" />{{ child.name }}
            </el-menu-item>
          </el-submenu>
          <el-menu-item v-else :key="item.path" :index="item.path">
            <i :class="item.icon || 'el-icon-menu'" />{{ item.name }}
          </el-menu-item>
        </template>
      </el-menu>
    </el-drawer>
  </el-container>
</template>

<script>
import UserMenu from '../components/UserMenu.vue'
import { fetchMyMenus, fetchMyPermissions } from '../api'

export default {
  components: {
    UserMenu
  },
  data() {
    return {
      permissionCodes: (this.$store.state.user && this.$store.state.user.permissionCodes) || [],
      adminMenus: [],
      sideCollapsed: false,
      mobileMenuVisible: false,
      isMobile: false
    }
  },
  computed: {
    asideWidth() {
      return this.sideCollapsed ? '76px' : '220px'
    },
    navButtonIcon() {
      if (this.isMobile) return 'el-icon-menu'
      return this.sideCollapsed ? 'el-icon-s-unfold' : 'el-icon-s-fold'
    },
    visibleAdminMenus() {
      const source = this.adminMenus.length ? this.adminMenus : this.defaultAdminMenus()
      return source.filter(item => !item.permissionCode || this.hasPermission(item.permissionCode))
    },
    adminMenuTree() {
      return this.removeEmptyDirectories(this.buildTree(this.visibleAdminMenus.filter(item => item.menuKind !== 'BUTTON')))
    }
  },
  async created() {
    await this.loadPermissions()
    await this.loadMenus()
  },
  mounted() {
    this.updateMobileState()
    window.addEventListener('resize', this.updateMobileState)
  },
  beforeDestroy() {
    window.removeEventListener('resize', this.updateMobileState)
  },
  methods: {
    updateMobileState() {
      this.isMobile = window.innerWidth <= 900
      if (!this.isMobile) {
        this.mobileMenuVisible = false
      }
    },
    handleNavButtonClick() {
      if (this.isMobile) {
        this.mobileMenuVisible = true
        return
      }
      this.sideCollapsed = !this.sideCollapsed
    },
    hasPermission(code) {
      const user = this.$store.state.user || {}
      return user.roleCode === 'ADMIN' || this.permissionCodes.includes(code)
    },
    async loadPermissions() {
      try {
        const result = await fetchMyPermissions()
      this.permissionCodes = result.permissionCodes || result.codes || []
        this.$store.commit('updateUser', {
          permissionCodes: this.permissionCodes,
          adminWorkspace: !!result.adminWorkspace,
          studentWorkspace: !!result.studentWorkspace
        })
        this.redirectIfNoDashboard()
      } catch (e) {
        this.permissionCodes = (this.$store.state.user && this.$store.state.user.permissionCodes) || []
      }
    },
    async loadMenus() {
      try {
        const result = await fetchMyMenus('ADMIN')
        this.adminMenus = Array.isArray(result) ? result : []
        this.redirectIfNoDashboard()
      } catch (e) {
        this.adminMenus = []
      }
    },
    redirectIfNoDashboard() {
      if (this.$route.path !== '/admin' || this.hasPermission('DASHBOARD')) return
      const item = this.flattenMenus(this.adminMenuTree).find(menu => menu.path && menu.path !== '/admin')
      if (item) this.$router.replace(item.path)
    },
    buildTree(list) {
      const map = {}
      const roots = []
      list.forEach(item => {
        map[item.id || item.path] = { ...item, children: [] }
      })
      list.forEach(item => {
        const key = item.id || item.path
        const node = map[key]
        if (item.parentId && map[item.parentId]) {
          map[item.parentId].children.push(node)
        } else {
          roots.push(node)
        }
      })
      return roots
    },
    removeEmptyDirectories(list) {
      return list.reduce((result, item) => {
        const children = this.removeEmptyDirectories(item.children || [])
        if (item.menuKind === 'DIR' && !children.length) {
          return result
        }
        result.push({ ...item, children })
        return result
      }, [])
    },
    flattenMenus(list) {
      return list.reduce((all, item) => all.concat(item, this.flattenMenus(item.children || [])), [])
    },
    defaultAdminMenus() {
      return [
        { id: 1, parentId: 0, name: '数据看板', path: '/admin', icon: 'el-icon-data-analysis', permissionCode: 'DASHBOARD', menuKind: 'MENU' },
        { id: 2, parentId: 0, name: '题库业务', path: '', icon: 'el-icon-folder-opened', permissionCode: '', menuKind: 'DIR' },
        { id: 3, parentId: 2, name: '题库管理', path: '/admin/question-banks', icon: 'el-icon-folder', permissionCode: 'QUESTION_BANK', menuKind: 'MENU' },
        { id: 4, parentId: 2, name: '知识点管理', path: '/admin/knowledge-points', icon: 'el-icon-collection', permissionCode: 'KNOWLEDGE_POINT', menuKind: 'MENU' },
        { id: 5, parentId: 2, name: '试卷管理', path: '/admin/papers', icon: 'el-icon-tickets', permissionCode: 'PAPER', menuKind: 'MENU' },
        { id: 6, parentId: 2, name: '题目管理', path: '/admin/questions', icon: 'el-icon-document', permissionCode: 'QUESTION', menuKind: 'MENU' },
        { id: 7, parentId: 2, name: '公告管理', path: '/admin/notices', icon: 'el-icon-news', permissionCode: 'NOTICE', menuKind: 'MENU' },
        { id: 17, parentId: 2, name: '考试任务', path: '/admin/exam-tasks', icon: 'el-icon-alarm-clock', permissionCode: 'EXAM_TASK', menuKind: 'MENU' },
        { id: 15, parentId: 0, name: 'AI对话', path: '/admin/ai-chat', icon: 'el-icon-chat-dot-round', permissionCode: 'AI_CHAT', menuKind: 'MENU' },
        { id: 8, parentId: 0, name: '系统管理', path: '', icon: 'el-icon-setting', permissionCode: '', menuKind: 'DIR' },
        { id: 9, parentId: 8, name: '用户管理', path: '/admin/users', icon: 'el-icon-user', permissionCode: 'USER_READ', menuKind: 'MENU' },
        { id: 10, parentId: 8, name: '操作日志', path: '/admin/operation-logs', icon: 'el-icon-notebook-2', permissionCode: 'OPERATION_LOG', menuKind: 'MENU' },
        { id: 11, parentId: 8, name: '角色管理', path: '/admin/roles', icon: 'el-icon-s-custom', permissionCode: 'ROLE_MANAGE', menuKind: 'MENU' },
        { id: 12, parentId: 8, name: '权限标识管理', path: '/admin/permission-codes', icon: 'el-icon-key', permissionCode: 'FUNCTION_MANAGE', menuKind: 'MENU' },
        { id: 13, parentId: 8, name: '菜单管理', path: '/admin/menus', icon: 'el-icon-s-operation', permissionCode: 'MENU_MANAGE', menuKind: 'MENU' },
        { id: 16, parentId: 8, name: '租户管理', path: '/admin/tenants', icon: 'el-icon-office-building', permissionCode: 'TENANT_MANAGE', menuKind: 'MENU' }
      ]
    }
  }
}
</script>

<style scoped>
.shell {
  background: transparent;
  min-height: 100vh;
}
.side {
  background: rgba(255, 255, 255, 0.94);
  border-right: 1px solid #dde7f1;
  box-shadow: 12px 0 30px rgba(28, 43, 65, 0.04);
  padding: 14px 12px;
  position: relative;
  transition: width 0.22s ease;
}
.brand {
  align-items: center;
  color: #142033;
  display: flex;
  gap: 12px;
  min-height: 64px;
  padding: 4px 8px 18px;
}
.brand-copy {
  overflow: hidden;
  white-space: nowrap;
}
.brand strong {
  display: block;
  font-size: 19px;
  font-weight: 800;
  line-height: 1.2;
}
.brand small {
  color: #8b97a8;
  display: block;
  font-size: 11px;
  font-weight: 700;
  margin-top: 4px;
  text-transform: uppercase;
}
.brand-mark {
  align-items: center;
  background: linear-gradient(135deg, #168f8a, #3b82f6);
  border-radius: 12px;
  box-shadow: 0 10px 18px rgba(22, 143, 138, 0.20);
  color: #fff;
  display: inline-flex;
  font-weight: 800;
  height: 38px;
  justify-content: center;
  width: 38px;
}
.admin-nav-button {
  align-items: center;
  background: linear-gradient(135deg, #ffffff, #f7fbfb);
  border: 1px solid #dce6f0;
  border-radius: 12px;
  box-shadow: 0 8px 18px rgba(28, 43, 65, 0.06);
  color: #536070;
  cursor: pointer;
  display: inline-flex;
  flex: 0 0 auto;
  height: 40px;
  justify-content: center;
  margin-right: 4px;
  transition: all 0.2s ease;
  width: 40px;
}
.admin-nav-button:hover {
  border-color: #b9ddd9;
  color: #168f8a;
  transform: translateY(-1px);
}
.topbar {
  align-items: center;
  background: rgba(255, 255, 255, 0.78);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid rgba(221, 231, 241, 0.86);
  display: flex;
  gap: 14px;
  justify-content: space-between;
  min-height: 68px;
  padding: 0 28px;
}
.topbar > div:not(.user-menu) {
  flex: 1;
  min-width: 0;
}
.topbar strong {
  color: #172033;
  display: block;
  font-size: 17px;
  font-weight: 800;
}
.topbar span {
  color: #8a94a6;
  display: block;
  font-size: 12px;
  margin-top: 4px;
}
.side /deep/ .el-menu {
  border-right: 0;
}
.side /deep/ .el-menu-item {
  border-radius: 10px;
  font-weight: 700;
  height: 44px;
  line-height: 44px;
  margin: 4px 0;
}
.side /deep/ .el-menu-item i,
.side /deep/ .el-submenu__title i {
  color: inherit;
  font-size: 18px;
  margin-right: 12px;
  text-align: center;
  width: 20px;
}
.side /deep/ .el-submenu__title {
  border-radius: 10px;
  font-weight: 700;
  height: 44px;
  line-height: 44px;
  margin: 4px 0;
}
.side /deep/ .el-menu-item.is-active {
  background: #e9f7f5;
  box-shadow: inset 3px 0 0 #168f8a;
}
.side /deep/ .el-menu-item:hover,
.side /deep/ .el-submenu__title:hover {
  background: #f3f8fb;
}
.side.collapsed {
  padding-left: 10px;
  padding-right: 10px;
}
.side.collapsed .brand {
  justify-content: center;
  padding-left: 0;
  padding-right: 0;
}
.side.collapsed .brand-copy,
.side.collapsed .menu-text {
  display: none;
}
.side.collapsed /deep/ .el-menu--collapse {
  width: 56px;
}
.side.collapsed /deep/ .el-menu-item {
  padding: 0 !important;
  text-align: center;
}
.side.collapsed /deep/ .el-submenu__title {
  padding: 0 !important;
  text-align: center;
}
.side.collapsed /deep/ .el-menu-item i,
.side.collapsed /deep/ .el-submenu__title i {
  margin-right: 0;
}
.drawer-title {
  align-items: center;
  color: #142033;
  display: flex;
  font-weight: 800;
  gap: 10px;
}
</style>

<style>
.admin-collapsed-menu-popper {
  background: #fff !important;
  border: 1px solid #dfe7f0 !important;
  border-radius: 10px !important;
  box-shadow: 0 14px 34px rgba(25, 42, 70, 0.16) !important;
  overflow: hidden;
  padding: 6px !important;
}
.admin-collapsed-menu-popper .el-menu,
.admin-collapsed-menu-popper .el-menu--popup {
  background: #fff !important;
  min-width: 176px;
}
.admin-collapsed-menu-popper .el-menu-item {
  background: #fff !important;
  border-radius: 8px;
  color: #536070 !important;
  font-weight: 700;
  margin: 2px 0;
}
.admin-collapsed-menu-popper .el-menu-item:hover {
  background: #f2f8f8 !important;
  color: #168f8a !important;
}
.admin-collapsed-menu-popper .el-menu-item.is-active {
  background: #e9f7f5 !important;
  color: #168f8a !important;
}
.mobile-admin-drawer .el-drawer__body {
  padding: 0 12px 18px;
}
.mobile-admin-drawer .el-menu {
  border-right: 0;
}
.mobile-admin-drawer .el-menu-item {
  border-radius: 10px;
  font-weight: 700;
  margin: 4px 0;
}
.mobile-admin-drawer .el-menu-item.is-active {
  background: #e9f7f5;
  color: #168f8a;
}
</style>

<style scoped>
@media (max-width: 900px) {
  .topbar {
    gap: 12px;
    min-height: 64px;
    padding: 0 14px;
  }

  .topbar > div:not(.user-menu) {
    min-width: 0;
  }

  .topbar strong,
  .topbar span {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .admin-nav-button {
    height: 38px;
    width: 38px;
  }
}
</style>
