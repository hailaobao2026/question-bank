SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci;
USE question_bank;

UPDATE role SET name = '超级管理员', description = '拥有系统全部功能权限' WHERE code = 'ADMIN';
UPDATE role SET name = '授权管理员', description = '可维护题库业务，用户管理只读' WHERE code = 'MANAGER';
UPDATE role SET name = '考生', description = '用户端刷题、考试和复习' WHERE code = 'STUDENT';

UPDATE function_permission SET name = '数据看板', module = '题库业务', description = '查看管理端数据看板' WHERE code = 'DASHBOARD';
UPDATE function_permission SET name = '题库管理', module = '题库业务', description = '维护题库及用户题库授权' WHERE code = 'QUESTION_BANK';
UPDATE function_permission SET name = '知识点管理', module = '题库业务', description = '维护知识点分类' WHERE code = 'KNOWLEDGE_POINT';
UPDATE function_permission SET name = '题目管理', module = '题库业务', description = '维护题目、导入题目和 AI 生成题目' WHERE code = 'QUESTION';
UPDATE function_permission SET name = '试卷管理', module = '题库业务', description = '维护试卷和组卷' WHERE code = 'PAPER';
UPDATE function_permission SET name = '公告管理', module = '题库业务', description = '维护用户端热点公告和富文本文章' WHERE code = 'NOTICE';
UPDATE function_permission SET name = 'AI对话', module = 'AI能力', description = '基于本地题库和大模型进行对话问答' WHERE code = 'AI_CHAT';
UPDATE function_permission SET name = '用户查看', module = '系统管理', description = '查看用户列表和用户授权信息' WHERE code = 'USER_READ';
UPDATE function_permission SET name = '用户维护', module = '系统管理', description = '新增、编辑、删除用户和重置密码' WHERE code = 'USER_WRITE';
UPDATE function_permission SET name = '操作日志', module = '系统管理', description = '查看用户操作记录' WHERE code = 'OPERATION_LOG';
UPDATE function_permission SET name = '角色管理', module = '系统管理', description = '维护角色并配置功能权限' WHERE code = 'ROLE_MANAGE';
UPDATE function_permission SET name = '权限标识管理', module = '系统管理', description = '维护接口和按钮使用的权限标识字典' WHERE code = 'FUNCTION_MANAGE';
UPDATE function_permission SET name = '菜单管理', module = '系统管理', description = '维护管理端、用户端菜单与按钮权限' WHERE code = 'MENU_MANAGE';
UPDATE function_permission SET name = '租户管理', module = '系统管理', description = '维护租户并查看租户数据归属' WHERE code = 'TENANT_MANAGE';
UPDATE function_permission SET name = '考试任务', module = '题库业务', description = '批量分发定时考试并查看统计报表' WHERE code = 'EXAM_TASK';
UPDATE function_permission SET name = '用户端首页', module = '用户端题库', description = '查看用户端首页' WHERE code = 'STUDENT_HOME';
UPDATE function_permission SET name = '章节练习', module = '用户端题库', description = '按知识点进行章节练习' WHERE code = 'STUDENT_PRACTICE';
UPDATE function_permission SET name = '模拟考试', module = '用户端题库', description = '参加模拟考试和查看模考记录' WHERE code = 'STUDENT_EXAM';
UPDATE function_permission SET name = '错题本', module = '用户端题库', description = '查看、复习和清理错题' WHERE code = 'STUDENT_WRONG_BOOK';
UPDATE function_permission SET name = '智能推荐', module = '用户端题库', description = '查看系统推荐练习' WHERE code = 'STUDENT_RECOMMENDATION';
UPDATE function_permission SET name = '成绩分析', module = '用户端题库', description = '查看考试成绩和复习记录' WHERE code = 'STUDENT_STATISTICS';
UPDATE function_permission SET name = '热点公告', module = '用户端题库', description = '查看热点公告和文章详情' WHERE code = 'STUDENT_NOTICE';
UPDATE function_permission SET name = '我的考试任务', module = '用户端题库', description = '查看并参加管理员分发的考试任务' WHERE code = 'STUDENT_TASK';

UPDATE menu_item SET name = CASE id
  WHEN 1 THEN '数据看板'
  WHEN 2 THEN '题库业务'
  WHEN 3 THEN '题库管理'
  WHEN 4 THEN '知识点管理'
  WHEN 5 THEN '试卷管理'
  WHEN 6 THEN '题目管理'
  WHEN 7 THEN '公告管理'
  WHEN 8 THEN '系统管理'
  WHEN 9 THEN '用户管理'
  WHEN 10 THEN '操作日志'
  WHEN 11 THEN '角色管理'
  WHEN 12 THEN '权限标识管理'
  WHEN 13 THEN '菜单管理'
  WHEN 14 THEN '用户维护'
  WHEN 15 THEN 'AI对话'
  WHEN 16 THEN '租户管理'
  WHEN 17 THEN '考试任务'
  WHEN 101 THEN '首页'
  WHEN 102 THEN '章节练习'
  WHEN 103 THEN '模拟考试'
  WHEN 104 THEN '错题本'
  WHEN 105 THEN '智能推荐'
  WHEN 106 THEN '成绩分析'
  WHEN 107 THEN '热点公告'
  WHEN 108 THEN '考试任务'
  ELSE name
END
WHERE id IN (1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,101,102,103,104,105,106,107,108);

UPDATE tenant SET name = '默认租户' WHERE code = 'DEFAULT';
UPDATE user SET real_name = '管理员' WHERE username = 'admin';
UPDATE user SET real_name = '授权管理员' WHERE username = 'manager';
UPDATE user SET real_name = '演示考生' WHERE username = 'student';

UPDATE question_bank SET name = '综合模拟题库', description = '系统默认综合题库，包含 Java、MySQL、Vue 等演示题。' WHERE id = 1;
UPDATE question_bank SET name = 'Java 基础题库', description = 'Java 基础、集合、异常、面向对象专项题库。' WHERE id = 2;
UPDATE question_bank SET name = 'MySQL 基础题库', description = 'MySQL 查询、索引、事务和表设计专项题库。' WHERE id = 3;

UPDATE knowledge_point SET name = 'Java 基础', description = '语法、集合、异常、面向对象' WHERE id = 1;
UPDATE knowledge_point SET name = 'MySQL 基础', description = 'SQL、索引、事务和表设计' WHERE id = 2;
UPDATE knowledge_point SET name = 'Vue 基础', description = '组件、路由、状态管理' WHERE id = 3;

UPDATE question SET title = 'Java 中用于表示键值对集合的接口是？', analysis = 'Map 用于存储 key-value 结构。' WHERE id = 1;
UPDATE question SET title = '以下哪些是 Java 集合接口？', analysis = 'List、Set、Map 都是常见集合接口。' WHERE id = 2;
UPDATE question SET title = 'MySQL 中用于加速查询的数据结构通常是？', analysis = '索引可以减少扫描范围，提升查询效率。' WHERE id = 3;
UPDATE question SET title = '事务的 ACID 中 I 表示隔离性。', correct_answer = '正确', analysis = 'I 是 Isolation，表示隔离性。' WHERE id = 4;
UPDATE question SET title = 'Vue2 中用于声明组件内部响应式数据的选项是？', analysis = 'data 返回组件内部响应式状态。' WHERE id = 5;

UPDATE question_option SET option_text = '视图' WHERE question_id = 3 AND option_key = 'A';
UPDATE question_option SET option_text = '索引' WHERE question_id = 3 AND option_key = 'B';
UPDATE question_option SET option_text = '触发器' WHERE question_id = 3 AND option_key = 'C';
UPDATE question_option SET option_text = '存储过程' WHERE question_id = 3 AND option_key = 'D';

UPDATE paper SET name = '智能题库演示卷' WHERE id = 1;

UPDATE notice SET
  title = '2026 年智能题库使用指南',
  content = '<h2>智能题库使用指南</h2><p>你可以在章节练习中按知识点刷题，也可以进入模拟考试完成整卷训练。</p><p><strong>建议：</strong>先使用背题模式熟悉知识点，再使用考试模式检验掌握情况。</p>'
WHERE id = 1;
UPDATE notice SET
  title = '如何高效复盘错题',
  content = '<h2>如何高效复盘错题</h2><p>错题本会记录你的历史错误答案、正确答案和解析。复盘时建议先遮住解析自己重新判断，再查看答案。</p><ul><li>优先复习多次错误的题目</li><li>看懂解析后标记已掌握</li><li>结合智能推荐继续练习薄弱知识点</li></ul>'
WHERE id = 2;
UPDATE notice SET
  title = '模拟考试注意事项',
  content = '<h2>模拟考试注意事项</h2><p>考试模式会展示倒计时，交卷后可以查看分数、证书、错题解析和历史作答记录。</p>'
WHERE id = 3;
