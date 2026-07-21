SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci;

DROP DATABASE IF EXISTS question_bank;
CREATE DATABASE question_bank DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE question_bank;

DROP TABLE IF EXISTS recommendation_record;
DROP TABLE IF EXISTS exam_task_ai_report;
DROP TABLE IF EXISTS exam_task_question_snapshot;
DROP TABLE IF EXISTS exam_task_user;
DROP TABLE IF EXISTS wrong_question;
DROP TABLE IF EXISTS answer_record;
DROP TABLE IF EXISTS exam_record;
DROP TABLE IF EXISTS exam_task;
DROP TABLE IF EXISTS question_comment;
DROP TABLE IF EXISTS paper_question;
DROP TABLE IF EXISTS paper;
DROP TABLE IF EXISTS question_option;
DROP TABLE IF EXISTS question;
DROP TABLE IF EXISTS user_question_bank;
DROP TABLE IF EXISTS question_bank;
DROP TABLE IF EXISTS knowledge_point;
DROP TABLE IF EXISTS ai_chat_message;
DROP TABLE IF EXISTS ai_chat_session;
DROP TABLE IF EXISTS notice;
DROP TABLE IF EXISTS user_operation_log;
DROP TABLE IF EXISTS role_permission;
DROP TABLE IF EXISTS role_menu;
DROP TABLE IF EXISTS menu_item;
DROP TABLE IF EXISTS function_permission;
DROP TABLE IF EXISTS role;
DROP TABLE IF EXISTS user;
DROP TABLE IF EXISTS tenant;

CREATE TABLE tenant (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  code VARCHAR(64) NOT NULL UNIQUE,
  name VARCHAR(128) NOT NULL,
  status TINYINT NOT NULL DEFAULT 1,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE role (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  code VARCHAR(32) NOT NULL UNIQUE,
  name VARCHAR(64) NOT NULL,
  description VARCHAR(255),
  status TINYINT NOT NULL DEFAULT 1
);

CREATE TABLE function_permission (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  code VARCHAR(64) NOT NULL UNIQUE,
  name VARCHAR(64) NOT NULL,
  module VARCHAR(64) NOT NULL,
  path VARCHAR(255),
  description VARCHAR(255),
  sort_order INT NOT NULL DEFAULT 0,
  status TINYINT NOT NULL DEFAULT 1
);

CREATE TABLE menu_item (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  parent_id BIGINT NOT NULL DEFAULT 0,
  name VARCHAR(64) NOT NULL,
  path VARCHAR(255) NOT NULL,
  component VARCHAR(255),
  icon VARCHAR(64),
  permission_code VARCHAR(64),
  menu_kind VARCHAR(16) NOT NULL DEFAULT 'MENU',
  menu_type VARCHAR(32) NOT NULL DEFAULT 'ADMIN',
  sort_order INT NOT NULL DEFAULT 0,
  status TINYINT NOT NULL DEFAULT 1,
  INDEX idx_menu_type_status (menu_type, status),
  INDEX idx_menu_permission (permission_code)
);

CREATE TABLE role_menu (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  role_code VARCHAR(32) NOT NULL,
  menu_id BIGINT NOT NULL,
  UNIQUE KEY uk_role_menu (role_code, menu_id),
  INDEX idx_role_menu_role (role_code)
);

CREATE TABLE role_permission (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  role_code VARCHAR(32) NOT NULL,
  function_code VARCHAR(64) NOT NULL,
  UNIQUE KEY uk_role_function (role_code, function_code),
  INDEX idx_role_permission_role (role_code)
);

CREATE TABLE user_operation_log (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT,
  tenant_id BIGINT NOT NULL DEFAULT 1,
  username VARCHAR(64),
  role_code VARCHAR(32),
  module VARCHAR(64),
  action VARCHAR(64),
  method VARCHAR(16),
  uri VARCHAR(255),
  query_string VARCHAR(500),
  ip VARCHAR(64),
  success TINYINT NOT NULL DEFAULT 1,
  status_code INT,
  duration_ms BIGINT DEFAULT 0,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_operation_user (user_id),
  INDEX idx_operation_tenant (tenant_id, created_at),
  INDEX idx_operation_created (created_at),
  INDEX idx_operation_module (module)
);

CREATE TABLE notice (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  title VARCHAR(128) NOT NULL,
  content MEDIUMTEXT NOT NULL,
  recommended TINYINT NOT NULL DEFAULT 0,
  status TINYINT NOT NULL DEFAULT 1,
  sort_order INT NOT NULL DEFAULT 0,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_notice_status (status),
  INDEX idx_notice_created (created_at)
);

CREATE TABLE ai_chat_session (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  title VARCHAR(128) NOT NULL,
  source_type VARCHAR(16) NOT NULL DEFAULT 'MIXED',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_ai_chat_session_user (user_id, updated_at)
);

CREATE TABLE ai_chat_message (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  session_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  role VARCHAR(16) NOT NULL,
  content MEDIUMTEXT NOT NULL,
  reasoning_content MEDIUMTEXT,
  thinking_duration_ms BIGINT NOT NULL DEFAULT 0,
  source_type VARCHAR(16) NOT NULL DEFAULT 'MIXED',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_ai_chat_message_session (session_id, created_at),
  INDEX idx_ai_chat_message_user (user_id)
);

CREATE TABLE user (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  username VARCHAR(64) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  real_name VARCHAR(64),
  avatar_url MEDIUMTEXT,
  role_code VARCHAR(32) NOT NULL,
  tenant_id BIGINT NOT NULL DEFAULT 1,
  status TINYINT NOT NULL DEFAULT 1,
  ai_enabled TINYINT NOT NULL DEFAULT 0,
  ai_use_personal_token TINYINT NOT NULL DEFAULT 0,
  deepseek_token_encrypted VARCHAR(1024),
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_user_tenant (tenant_id)
);

CREATE TABLE knowledge_point (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  bank_id BIGINT NOT NULL DEFAULT 1,
  parent_id BIGINT DEFAULT 0,
  name VARCHAR(128) NOT NULL,
  description VARCHAR(255),
  sort_order INT DEFAULT 0,
  INDEX idx_knowledge_bank (bank_id)
);

CREATE TABLE question_bank (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  tenant_id BIGINT NOT NULL DEFAULT 1,
  owner_user_id BIGINT,
  name VARCHAR(128) NOT NULL,
  description VARCHAR(255),
  status TINYINT NOT NULL DEFAULT 1,
  sort_order INT DEFAULT 0,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_bank_tenant (tenant_id),
  INDEX idx_bank_owner (owner_user_id)
);

CREATE TABLE user_question_bank (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  bank_id BIGINT NOT NULL,
  access_type VARCHAR(16) NOT NULL DEFAULT 'VIEW',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uk_user_bank_type (user_id, bank_id, access_type),
  INDEX idx_user_bank_user (user_id),
  INDEX idx_user_bank_bank (bank_id),
  INDEX idx_user_bank_type (user_id, access_type)
);

CREATE TABLE question (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  bank_id BIGINT NOT NULL DEFAULT 1,
  knowledge_point_id BIGINT NOT NULL,
  type VARCHAR(32) NOT NULL COMMENT 'SINGLE/MULTIPLE/JUDGE/FILL/CALCULATION/DRAWING',
  title MEDIUMTEXT NOT NULL,
  difficulty VARCHAR(32) NOT NULL COMMENT 'EASY/MEDIUM/HARD',
  score DECIMAL(8,2) NOT NULL DEFAULT 1.00,
  correct_answer MEDIUMTEXT NOT NULL,
  analysis MEDIUMTEXT,
  status TINYINT NOT NULL DEFAULT 1,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_question_bank (bank_id),
  INDEX idx_question_kp (knowledge_point_id)
);

CREATE TABLE question_option (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  question_id BIGINT NOT NULL,
  option_key VARCHAR(8) NOT NULL,
  option_text VARCHAR(500) NOT NULL,
  sort_order INT DEFAULT 0,
  UNIQUE KEY uk_question_option (question_id, option_key),
  INDEX idx_option_question (question_id)
);

CREATE TABLE paper (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  bank_id BIGINT NOT NULL DEFAULT 1,
  name VARCHAR(128) NOT NULL,
  duration_minutes INT NOT NULL DEFAULT 45,
  total_score DECIMAL(8,2) NOT NULL DEFAULT 0.00,
  status TINYINT NOT NULL DEFAULT 1,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_paper_bank (bank_id)
);

CREATE TABLE paper_question (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  paper_id BIGINT NOT NULL,
  question_id BIGINT NOT NULL,
  score DECIMAL(8,2) NOT NULL DEFAULT 1.00,
  sort_order INT DEFAULT 0,
  UNIQUE KEY uk_paper_question (paper_id, question_id),
  INDEX idx_paper_question (paper_id)
);

CREATE TABLE question_comment (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  question_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  content VARCHAR(500) NOT NULL,
  visibility VARCHAR(16) NOT NULL DEFAULT 'PUBLIC',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_comment_question (question_id),
  INDEX idx_comment_user (user_id)
);

CREATE TABLE exam_record (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  paper_id BIGINT NOT NULL,
  bank_id BIGINT NOT NULL DEFAULT 1,
  task_id BIGINT,
  attempt_no INT,
  forced_submit TINYINT NOT NULL DEFAULT 0,
  score DECIMAL(8,2) DEFAULT 0.00,
  total_score DECIMAL(8,2) DEFAULT 0.00,
  duration_seconds INT DEFAULT 0,
  start_time DATETIME,
  submit_time DATETIME,
  INDEX idx_exam_user (user_id),
  INDEX idx_exam_paper (paper_id),
  INDEX idx_exam_task_user (task_id, user_id),
  INDEX idx_exam_bank_user (bank_id, user_id)
);

CREATE TABLE exam_task (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  tenant_id BIGINT NOT NULL,
  bank_id BIGINT NOT NULL,
  paper_id BIGINT NOT NULL,
  name VARCHAR(128) NOT NULL,
  description VARCHAR(500),
  schedule_type VARCHAR(20) NOT NULL DEFAULT 'PERMANENT',
  start_time DATETIME,
  end_time DATETIME,
  max_attempts INT NOT NULL DEFAULT 1,
  pass_score DECIMAL(8,2),
  stop_after_pass TINYINT NOT NULL DEFAULT 1,
  result_publish_type VARCHAR(20) NOT NULL DEFAULT 'IMMEDIATE',
  notify_enabled TINYINT NOT NULL DEFAULT 1,
  status TINYINT NOT NULL DEFAULT 0,
  created_by BIGINT NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  published_at DATETIME,
  INDEX idx_exam_task_tenant (tenant_id, status),
  INDEX idx_exam_task_paper (paper_id)
);

CREATE TABLE exam_task_user (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  task_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'ASSIGNED',
  attempts_used INT NOT NULL DEFAULT 0,
  best_score DECIMAL(8,2) NOT NULL DEFAULT 0,
  best_record_id BIGINT,
  assigned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  completed_at DATETIME,
  read_at DATETIME,
  UNIQUE KEY uk_exam_task_user (task_id, user_id),
  INDEX idx_exam_task_user_user (user_id, status)
);

CREATE TABLE exam_task_question_snapshot (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  task_id BIGINT NOT NULL,
  original_question_id BIGINT NOT NULL,
  knowledge_point_id BIGINT,
  type VARCHAR(32) NOT NULL,
  title MEDIUMTEXT NOT NULL,
  options_json MEDIUMTEXT,
  correct_answer MEDIUMTEXT NOT NULL,
  analysis MEDIUMTEXT,
  score DECIMAL(8,2) NOT NULL DEFAULT 1,
  sort_order INT NOT NULL DEFAULT 0,
  INDEX idx_exam_task_snapshot (task_id, sort_order)
);

CREATE TABLE exam_task_ai_report (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  task_id BIGINT NOT NULL,
  content MEDIUMTEXT NOT NULL,
  generated_by BIGINT,
  generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uk_exam_task_ai_report (task_id)
);

CREATE TABLE answer_record (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  question_id BIGINT NOT NULL,
  bank_id BIGINT NOT NULL DEFAULT 1,
  exam_record_id BIGINT,
  user_answer MEDIUMTEXT,
  correct TINYINT NOT NULL DEFAULT 0,
  duration_seconds INT DEFAULT 0,
  answered_at DATETIME,
  INDEX idx_answer_user (user_id),
  INDEX idx_answer_question (question_id),
  INDEX idx_answer_bank_user (bank_id, user_id)
);

CREATE TABLE wrong_question (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  question_id BIGINT NOT NULL,
  bank_id BIGINT NOT NULL DEFAULT 1,
  mastered TINYINT NOT NULL DEFAULT 0,
  wrong_count INT NOT NULL DEFAULT 1,
  last_wrong_at DATETIME,
  UNIQUE KEY uk_wrong_user_question (user_id, question_id),
  INDEX idx_wrong_bank_user (bank_id, user_id)
);

CREATE TABLE recommendation_record (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  knowledge_point_id BIGINT,
  reason VARCHAR(255),
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_recommend_user (user_id)
);

INSERT INTO role(code, name, description, status) VALUES
('ADMIN', '超级管理员', '拥有系统全部功能权限', 1),
('MANAGER', '授权管理员', '可维护题库业务，用户管理只读', 1),
('STUDENT', '考生', '用户端刷题、考试和复习', 1);

INSERT INTO function_permission(code, name, module, path, description, sort_order, status) VALUES
('DASHBOARD', '数据看板', '题库业务', '/admin', '查看管理端数据看板', 10, 1),
('QUESTION_BANK', '题库管理', '题库业务', '/admin/question-banks', '维护题库及用户题库授权', 20, 1),
('KNOWLEDGE_POINT', '知识点管理', '题库业务', '/admin/knowledge-points', '维护知识点分类', 30, 1),
('QUESTION', '题目管理', '题库业务', '/admin/questions', '维护题目、导入题目和 AI 生成题目', 40, 1),
('PAPER', '试卷管理', '题库业务', '/admin/papers', '维护试卷和组卷', 50, 1),
('NOTICE', '公告管理', '题库业务', '/admin/notices', '维护用户端热点公告和富文本文章', 55, 1),
('AI_CHAT', 'AI对话', 'AI能力', '/admin/ai-chat', '基于本地题库和大模型进行对话问答', 58, 1),
('USER_READ', '用户查看', '系统管理', '/admin/users', '查看用户列表和用户授权信息', 60, 1),
('USER_WRITE', '用户维护', '系统管理', '/admin/users', '新增、编辑、删除用户和重置密码', 70, 1),
('OPERATION_LOG', '操作日志', '系统管理', '/admin/operation-logs', '查看用户操作记录', 80, 1),
('ROLE_MANAGE', '角色管理', '系统管理', '/admin/roles', '维护角色并配置功能权限', 90, 1),
('FUNCTION_MANAGE', '权限标识管理', '系统管理', '/admin/permission-codes', '维护接口和按钮使用的权限标识字典', 100, 1),
('MENU_MANAGE', '菜单管理', '系统管理', '/admin/menus', '维护管理端、用户端菜单与按钮权限', 110, 1),
('TENANT_MANAGE', '租户管理', '系统管理', '/admin/tenants', '维护租户并查看租户数据归属', 120, 1),
('EXAM_TASK', '考试任务', '题库业务', '/admin/exam-tasks', '批量分发定时考试并查看统计报表', 125, 1),
('STUDENT_HOME', '用户端首页', '用户端题库', '/student', '查看用户端首页', 200, 1),
('STUDENT_PRACTICE', '章节练习', '用户端题库', '/student/practice', '按知识点进行章节练习', 210, 1),
('STUDENT_EXAM', '模拟考试', '用户端题库', '/student/exam', '参加模拟考试和查看模考记录', 220, 1),
('STUDENT_WRONG_BOOK', '错题本', '用户端题库', '/student/wrong-book', '查看、复习和清理错题', 230, 1),
('STUDENT_RECOMMENDATION', '智能推荐', '用户端题库', '/student/recommendation', '查看系统推荐练习', 240, 1),
('STUDENT_STATISTICS', '成绩分析', '用户端题库', '/student/statistics', '查看考试成绩和复习记录', 250, 1),
('STUDENT_NOTICE', '热点公告', '用户端题库', '/student/notices', '查看热点公告和文章详情', 260, 1),
('STUDENT_TASK', '我的考试任务', '用户端题库', '/student/tasks', '查看并参加管理员分发的考试任务', 270, 1);

INSERT INTO role_permission(role_code, function_code) VALUES
('ADMIN', 'DASHBOARD'), ('ADMIN', 'QUESTION_BANK'), ('ADMIN', 'KNOWLEDGE_POINT'), ('ADMIN', 'QUESTION'), ('ADMIN', 'PAPER'),
('ADMIN', 'NOTICE'), ('ADMIN', 'AI_CHAT'), ('ADMIN', 'USER_READ'), ('ADMIN', 'USER_WRITE'), ('ADMIN', 'OPERATION_LOG'), ('ADMIN', 'ROLE_MANAGE'), ('ADMIN', 'FUNCTION_MANAGE'), ('ADMIN', 'MENU_MANAGE'), ('ADMIN', 'TENANT_MANAGE'),
('ADMIN', 'EXAM_TASK'),
('MANAGER', 'DASHBOARD'), ('MANAGER', 'QUESTION_BANK'), ('MANAGER', 'KNOWLEDGE_POINT'), ('MANAGER', 'QUESTION'), ('MANAGER', 'PAPER'), ('MANAGER', 'NOTICE'),
('MANAGER', 'AI_CHAT'), ('MANAGER', 'USER_READ'), ('MANAGER', 'OPERATION_LOG'), ('MANAGER', 'EXAM_TASK'),
('STUDENT', 'STUDENT_HOME'), ('STUDENT', 'STUDENT_PRACTICE'), ('STUDENT', 'STUDENT_EXAM'),
('STUDENT', 'STUDENT_WRONG_BOOK'), ('STUDENT', 'STUDENT_RECOMMENDATION'), ('STUDENT', 'STUDENT_STATISTICS'), ('STUDENT', 'STUDENT_NOTICE'), ('STUDENT', 'STUDENT_TASK');

INSERT INTO menu_item(id, parent_id, name, path, component, icon, permission_code, menu_kind, menu_type, sort_order, status) VALUES
(1, 0, '数据看板', '/admin', 'admin/Dashboard', 'el-icon-data-analysis', 'DASHBOARD', 'MENU', 'ADMIN', 10, 1),
(2, 0, '题库业务', '', NULL, 'el-icon-folder-opened', '', 'DIR', 'ADMIN', 20, 1),
(3, 2, '题库管理', '/admin/question-banks', 'admin/QuestionBankManage', 'el-icon-folder', 'QUESTION_BANK', 'MENU', 'ADMIN', 21, 1),
(4, 2, '知识点管理', '/admin/knowledge-points', 'admin/KnowledgePoints', 'el-icon-collection', 'KNOWLEDGE_POINT', 'MENU', 'ADMIN', 22, 1),
(5, 2, '试卷管理', '/admin/papers', 'admin/PaperManage', 'el-icon-tickets', 'PAPER', 'MENU', 'ADMIN', 23, 1),
(6, 2, '题目管理', '/admin/questions', 'admin/QuestionManage', 'el-icon-document', 'QUESTION', 'MENU', 'ADMIN', 24, 1),
(7, 2, '公告管理', '/admin/notices', 'admin/NoticeManage', 'el-icon-news', 'NOTICE', 'MENU', 'ADMIN', 25, 1),
(17, 2, '考试任务', '/admin/exam-tasks', 'admin/ExamTaskManage', 'el-icon-alarm-clock', 'EXAM_TASK', 'MENU', 'ADMIN', 26, 1),
(15, 0, 'AI对话', '/admin/ai-chat', 'admin/AiChat', 'el-icon-chat-dot-round', 'AI_CHAT', 'MENU', 'ADMIN', 28, 1),
(8, 0, '系统管理', '', NULL, 'el-icon-setting', '', 'DIR', 'ADMIN', 30, 1),
(9, 8, '用户管理', '/admin/users', 'admin/UserManage', 'el-icon-user', 'USER_READ', 'MENU', 'ADMIN', 31, 1),
(10, 8, '操作日志', '/admin/operation-logs', 'admin/OperationLogs', 'el-icon-notebook-2', 'OPERATION_LOG', 'MENU', 'ADMIN', 32, 1),
(11, 8, '角色管理', '/admin/roles', 'admin/RoleManage', 'el-icon-s-custom', 'ROLE_MANAGE', 'MENU', 'ADMIN', 33, 1),
(12, 8, '权限标识管理', '/admin/permission-codes', 'admin/FunctionManage', 'el-icon-key', 'FUNCTION_MANAGE', 'MENU', 'ADMIN', 34, 1),
(13, 8, '菜单管理', '/admin/menus', 'admin/MenuManage', 'el-icon-s-operation', 'MENU_MANAGE', 'MENU', 'ADMIN', 35, 1),
(16, 8, '租户管理', '/admin/tenants', 'admin/TenantManage', 'el-icon-office-building', 'TENANT_MANAGE', 'MENU', 'ADMIN', 36, 1),
(14, 9, '用户维护', '', NULL, 'el-icon-edit', 'USER_WRITE', 'BUTTON', 'ADMIN', 1, 1),
(101, 0, '首页', '/student', 'student/Home', 'el-icon-house', 'STUDENT_HOME', 'MENU', 'STUDENT', 10, 1),
(102, 0, '章节练习', '/student/practice', 'student/Practice', 'el-icon-edit-outline', 'STUDENT_PRACTICE', 'MENU', 'STUDENT', 20, 1),
(103, 0, '模拟考试', '/student/exam', 'student/Exam', 'el-icon-document-checked', 'STUDENT_EXAM', 'MENU', 'STUDENT', 30, 1),
(104, 0, '错题本', '/student/wrong-book', 'student/WrongBook', 'el-icon-warning-outline', 'STUDENT_WRONG_BOOK', 'MENU', 'STUDENT', 40, 1),
(105, 0, '智能推荐', '/student/recommendation', 'student/Recommendation', 'el-icon-magic-stick', 'STUDENT_RECOMMENDATION', 'MENU', 'STUDENT', 50, 1),
(106, 0, '成绩分析', '/student/statistics', 'student/Statistics', 'el-icon-data-line', 'STUDENT_STATISTICS', 'MENU', 'STUDENT', 60, 1),
(107, 0, '热点公告', '/student/notices', 'student/Notices', 'el-icon-news', 'STUDENT_NOTICE', 'MENU', 'STUDENT', 70, 1),
(108, 0, '考试任务', '/student/tasks', 'student/ExamTasks', 'el-icon-alarm-clock', 'STUDENT_TASK', 'MENU', 'STUDENT', 35, 1);

INSERT INTO role_menu(role_code, menu_id)
SELECT rp.role_code, mi.id
FROM role_permission rp
JOIN menu_item mi ON mi.permission_code = rp.function_code;

INSERT INTO notice(title, content, recommended, status, sort_order) VALUES
('2026 年智能题库使用指南', '<h2>智能题库使用指南</h2><p>你可以在章节练习中按知识点刷题，也可以进入模拟考试完成整卷训练。</p><p><strong>建议：</strong>先使用背题模式熟悉知识点，再使用考试模式检验掌握情况。</p>', 1, 1, 1),
('如何高效复盘错题', '<h2>如何高效复盘错题</h2><p>错题本会记录你的历史错误答案、正确答案和解析。复盘时建议先遮住解析自己重新判断，再查看答案。</p><ul><li>优先复习多次错误的题目</li><li>看懂解析后标记已掌握</li><li>结合智能推荐继续练习薄弱知识点</li></ul>', 1, 1, 2),
('模拟考试注意事项', '<h2>模拟考试注意事项</h2><p>考试模式会展示倒计时，交卷后可以查看分数、证书、错题解析和历史作答记录。</p>', 0, 1, 3);

INSERT INTO tenant(id, code, name, status) VALUES
(1, 'DEFAULT', '默认租户', 1);

INSERT INTO user(username, password_hash, real_name, role_code, tenant_id, status, ai_enabled) VALUES
('admin', '!PASSWORD_NOT_INITIALIZED!', '管理员', 'ADMIN', 1, 1, 1),
('manager', '!PASSWORD_NOT_INITIALIZED!', '授权管理员', 'MANAGER', 1, 1, 0),
('student', '!PASSWORD_NOT_INITIALIZED!', '演示考生', 'STUDENT', 1, 1, 1);

INSERT INTO question_bank(tenant_id, owner_user_id, name, description, status, sort_order) VALUES
(1, 1, '综合模拟题库', '系统默认综合题库，包含 Java、MySQL、Vue 等演示题。', 1, 1),
(1, 1, 'Java 基础题库', 'Java 基础、集合、异常、面向对象专项题库。', 1, 2),
(1, 1, 'MySQL 基础题库', 'MySQL 查询、索引、事务和表设计专项题库。', 1, 3);

INSERT INTO user_question_bank(user_id, bank_id, access_type) VALUES
(1, 1, 'MANAGE'), (1, 2, 'MANAGE'), (1, 3, 'MANAGE'),
(2, 1, 'MANAGE'),
(3, 1, 'VIEW');

INSERT INTO knowledge_point(bank_id, parent_id, name, description, sort_order) VALUES
(1, 0, 'Java 基础', '语法、集合、异常、面向对象', 1),
(1, 0, 'MySQL 基础', 'SQL、索引、事务和表设计', 2),
(1, 0, 'Vue 基础', '组件、路由、状态管理', 3);

INSERT INTO question(bank_id, knowledge_point_id, type, title, difficulty, score, correct_answer, analysis) VALUES
(1, 1, 'SINGLE', 'Java 中用于表示键值对集合的接口是？', 'EASY', 1.00, 'B', 'Map 用于存储 key-value 结构。'),
(1, 1, 'MULTIPLE', '以下哪些是 Java 集合接口？', 'EASY', 1.50, 'A,B,C', 'List、Set、Map 都是常见集合接口。'),
(1, 2, 'SINGLE', 'MySQL 中用于加速查询的数据结构通常是？', 'EASY', 1.00, 'B', '索引可以减少扫描范围，提升查询效率。'),
(1, 2, 'JUDGE', '事务的 ACID 中 I 表示隔离性。', 'EASY', 0.50, '正确', 'I 是 Isolation，表示隔离性。'),
(1, 3, 'SINGLE', 'Vue2 中用于声明组件内部响应式数据的选项是？', 'EASY', 1.00, 'C', 'data 返回组件内部响应式状态。');

INSERT INTO question_option(question_id, option_key, option_text, sort_order) VALUES
(1, 'A', 'List', 1), (1, 'B', 'Map', 2), (1, 'C', 'Set', 3), (1, 'D', 'Queue', 4),
(2, 'A', 'List', 1), (2, 'B', 'Set', 2), (2, 'C', 'Map', 3), (2, 'D', 'Thread', 4),
(3, 'A', '视图', 1), (3, 'B', '索引', 2), (3, 'C', '触发器', 3), (3, 'D', '存储过程', 4),
(5, 'A', 'methods', 1), (5, 'B', 'props', 2), (5, 'C', 'data', 3), (5, 'D', 'watch', 4);

INSERT INTO paper(bank_id, name, duration_minutes, total_score, status) VALUES (1, '智能题库演示卷', 30, 5.00, 1);
INSERT INTO paper_question(paper_id, question_id, score, sort_order) VALUES
(1, 1, 1.00, 1), (1, 2, 1.50, 2), (1, 3, 1.00, 3), (1, 4, 0.50, 4), (1, 5, 1.00, 5);
