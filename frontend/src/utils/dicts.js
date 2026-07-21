export function questionTypeText(type) {
  const map = {
    SINGLE: '单选题',
    MULTIPLE: '多选题',
    JUDGE: '判断题',
    FILL: '填空题',
    CALCULATION: '计算题',
    DRAWING: '作图题'
  }
  return map[type] || type || '-'
}

export function difficultyText(difficulty) {
  const map = {
    EASY: '简单',
    MEDIUM: '中等',
    HARD: '困难'
  }
  return map[difficulty] || difficulty || '-'
}
