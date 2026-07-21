const ADMIN_PATHS = {
  DASHBOARD: '/admin',
  QUESTION_BANK: '/admin/question-banks',
  KNOWLEDGE_POINT: '/admin/knowledge-points',
  PAPER: '/admin/papers',
  QUESTION: '/admin/questions',
  NOTICE: '/admin/notices',
  AI_CHAT: '/admin/ai-chat',
  USER_READ: '/admin/users',
  OPERATION_LOG: '/admin/operation-logs',
  ROLE_MANAGE: '/admin/roles',
  FUNCTION_MANAGE: '/admin/permission-codes',
  MENU_MANAGE: '/admin/menus',
  TENANT_MANAGE: '/admin/tenants'
}

const STUDENT_PATHS = {
  STUDENT_HOME: '/student',
  STUDENT_PRACTICE: '/student/practice',
  STUDENT_EXAM: '/student/exam',
  STUDENT_WRONG_BOOK: '/student/wrong-book',
  STUDENT_RECOMMENDATION: '/student/recommendation',
  STUDENT_STATISTICS: '/student/statistics',
  STUDENT_NOTICE: '/student/notices'
}

const firstPath = (user, paths) => {
  const codes = (user && user.permissionCodes) || []
  const code = Object.keys(paths).find(item => codes.includes(item))
  return code ? paths[code] : ''
}

export const hasAdminWorkspace = user => {
  if (user && typeof user.adminWorkspace === 'boolean') return user.adminWorkspace
  return !!(user && ['ADMIN', 'MANAGER'].includes(user.roleCode))
}

export const hasStudentWorkspace = user => {
  if (user && typeof user.studentWorkspace === 'boolean') return user.studentWorkspace
  return !!(user && user.roleCode === 'STUDENT')
}

export const firstAdminPath = user => {
  if (!hasAdminWorkspace(user)) return ''
  return firstPath(user, ADMIN_PATHS) || '/admin'
}

export const firstStudentPath = user => {
  if (!hasStudentWorkspace(user)) return ''
  return firstPath(user, STUDENT_PATHS) || '/student'
}

export const defaultWorkspacePath = user => firstStudentPath(user) || firstAdminPath(user) || '/login'
