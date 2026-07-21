import Vue from 'vue'
import Router from 'vue-router'
import store from '../store'
import Login from '../views/Login.vue'
import AdminLayout from '../layout/AdminLayout.vue'
import StudentLayout from '../layout/StudentLayout.vue'
import AdminDashboard from '../views/admin/Dashboard.vue'
import QuestionBankManage from '../views/admin/QuestionBankManage.vue'
import KnowledgePoints from '../views/admin/KnowledgePoints.vue'
import QuestionManage from '../views/admin/QuestionManage.vue'
import PaperManage from '../views/admin/PaperManage.vue'
import NoticeManage from '../views/admin/NoticeManage.vue'
import UserManage from '../views/admin/UserManage.vue'
import RoleManage from '../views/admin/RoleManage.vue'
import FunctionManage from '../views/admin/FunctionManage.vue'
import MenuManage from '../views/admin/MenuManage.vue'
import OperationLogs from '../views/admin/OperationLogs.vue'
import AiChat from '../views/admin/AiChat.vue'
import TenantManage from '../views/admin/TenantManage.vue'
import ExamTaskManage from '../views/admin/ExamTaskManage.vue'
import ExamTaskReport from '../views/admin/ExamTaskReport.vue'
import StudentHome from '../views/student/Home.vue'
import Practice from '../views/student/Practice.vue'
import Exam from '../views/student/Exam.vue'
import WrongBook from '../views/student/WrongBook.vue'
import Recommendation from '../views/student/Recommendation.vue'
import Statistics from '../views/student/Statistics.vue'
import Notices from '../views/student/Notices.vue'
import NoticeDetail from '../views/student/NoticeDetail.vue'
import ExamTasks from '../views/student/ExamTasks.vue'
import { defaultWorkspacePath, hasAdminWorkspace, hasStudentWorkspace } from '../utils/workspace'

Vue.use(Router)

const router = new Router({
  routes: [
    { path: '/login', component: Login },
    {
      path: '/admin',
      component: AdminLayout,
      meta: { workspace: 'ADMIN' },
      children: [
        { path: '', component: AdminDashboard },
        { path: 'question-banks', component: QuestionBankManage },
        { path: 'knowledge-points', component: KnowledgePoints },
        { path: 'questions', component: QuestionManage },
        { path: 'papers', component: PaperManage },
        { path: 'notices', component: NoticeManage },
        { path: 'users', component: UserManage },
        { path: 'roles', component: RoleManage },
        { path: 'permission-codes', component: FunctionManage },
        { path: 'menus', component: MenuManage },
        { path: 'operation-logs', component: OperationLogs },
        { path: 'ai-chat', component: AiChat },
        { path: 'tenants', component: TenantManage }
        ,{ path: 'exam-tasks', component: ExamTaskManage }
        ,{ path: 'exam-tasks/:id/report', component: ExamTaskReport }
      ]
    },
    {
      path: '/student',
      component: StudentLayout,
      meta: { workspace: 'STUDENT' },
      children: [
        { path: '', component: StudentHome },
        { path: 'practice', component: Practice },
        { path: 'exam', component: Exam },
        { path: 'wrong-book', component: WrongBook },
        { path: 'recommendation', component: Recommendation },
        { path: 'statistics', component: Statistics },
        { path: 'notices', component: Notices },
        { path: 'notices/:id', component: NoticeDetail }
        ,{ path: 'tasks', component: ExamTasks }
      ]
    },
    { path: '*', redirect: '/login' }
  ]
})

router.beforeEach((to, from, next) => {
  if (to.path === '/login') {
    next()
    return
  }
  if (!store.state.token) {
    next('/login')
    return
  }
  const workspaceRoute = to.matched.find(item => item.meta.workspace)
  const workspace = workspaceRoute && workspaceRoute.meta.workspace
  const user = store.state.user || {}
  if ((workspace === 'ADMIN' && !hasAdminWorkspace(user)) ||
      (workspace === 'STUDENT' && !hasStudentWorkspace(user))) {
    next(defaultWorkspacePath(user))
    return
  }
  next()
})

export default router
