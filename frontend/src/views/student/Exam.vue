<template>
  <div class="page">
    <div v-if="!examRecordId && !record" class="exam-home">
      <div class="exam-search">
        <el-input
          v-model="searchKeyword"
          clearable
          prefix-icon="el-icon-search"
          placeholder="输入关键词搜索试卷"
        />
        <el-button type="primary" plain @click="searchKeyword = searchKeyword.trim()">搜索</el-button>
      </div>
      <div class="exam-home-header">
        <div>
          <h2 class="page-title">模拟考试</h2>
          <p class="muted">选择一套试卷开始考试，或查看历史模考记录进行复盘。</p>
        </div>
      </div>
      <div v-if="filteredPapers.length" class="paper-grid">
        <article v-for="paper in filteredPapers" :key="paper.id" class="paper-card">
          <div>
            <h3>{{ paper.name }}</h3>
            <p>
              试题{{ paperQuestionCount(paper) }}道，
              总分{{ paper.totalScore || 0 }}，
              考试时间{{ paper.durationMinutes || 45 }}分钟
            </p>
          </div>
          <div class="paper-actions">
            <button @click="startPaper(paper, 'MEMORY')">开始背题</button>
            <button class="primary" @click="startPaper(paper, 'EXAM')">开始模考</button>
            <button @click="openPaperRecords(paper)">模考记录</button>
          </div>
        </article>
      </div>
      <el-empty v-else description="没有找到匹配的试卷" />
    </div>

    <div v-if="examRecordId || record" class="toolbar">
      <h2 class="page-title">模拟考试</h2>
      <div>
        <el-button @click="backToPaperList">返回试卷列表</el-button>
        <el-button v-if="record" type="primary" @click="start">再练一套</el-button>
      </div>
    </div>
    <div v-if="examRecordId && !record" class="panel">
      <div class="exam-header">
        <div class="exam-progress-block">
          <el-progress :percentage="progress" :stroke-width="10" />
          <div v-if="mode === 'EXAM'" class="countdown-card" :class="{ warning: remainingSeconds <= 300 }">
            <i class="el-icon-time" />
            <span>剩余时间</span>
            <strong>{{ remainingTimeText }}</strong>
          </div>
        </div>
        <div class="exam-actions">
          <el-button icon="el-icon-menu" @click="overviewVisible = true">查看全部题目</el-button>
          <el-button type="primary" @click="submit()">交卷</el-button>
        </div>
      </div>

      <div v-if="currentQuestion" class="question-card exam-question-card">
        <div class="exam-question-scroll">
          <div class="question-meta">
            <el-tag>{{ typeText(currentQuestion.type) }}</el-tag>
            <span class="muted">第 {{ currentIndex + 1 }} / {{ questions.length }} 题</span>
          </div>
          <div class="question-title">
            <span>{{ currentIndex + 1 }}.</span>
            <div class="rich-content" v-html="currentQuestion.title" />
          </div>
          <el-checkbox-group
            v-if="currentQuestion.type === 'MULTIPLE'"
            v-model="answers[currentQuestion.id]"
            class="option-list"
            :disabled="isMemorySubmitted(currentQuestion)">
            <el-checkbox v-for="option in choiceOptions(currentQuestion)" :key="option.optionKey" :label="option.optionKey">
              {{ optionText(option) }}
            </el-checkbox>
          </el-checkbox-group>
          <el-radio-group
            v-else-if="currentQuestion.type === 'SINGLE'"
            v-model="answers[currentQuestion.id]"
            class="option-list"
            :disabled="isMemoryAutoLocked(currentQuestion)">
            <el-radio v-for="option in choiceOptions(currentQuestion)" :key="option.optionKey" :label="option.optionKey">
              {{ optionText(option) }}
            </el-radio>
          </el-radio-group>
          <el-radio-group
            v-else-if="currentQuestion.type === 'JUDGE'"
            v-model="answers[currentQuestion.id]"
            :disabled="isMemoryAutoLocked(currentQuestion)">
            <el-radio label="正确">正确</el-radio>
            <el-radio label="错误">错误</el-radio>
          </el-radio-group>
          <el-input
            v-else-if="currentQuestion.type === 'FILL'"
            v-model="answers[currentQuestion.id]"
            clearable
            placeholder="请输入答案"
            :disabled="isMemorySubmitted(currentQuestion)"
          />
          <el-input
            v-else-if="currentQuestion.type === 'CALCULATION'"
            v-model="answers[currentQuestion.id]"
            type="textarea"
            :rows="5"
            placeholder="请输入计算结果，可同时填写计算过程"
            :disabled="isMemorySubmitted(currentQuestion)"
          />
          <div v-else-if="currentQuestion.type === 'DRAWING'" class="drawing-answer">
            <input ref="drawingFile" class="hidden-file" type="file" accept="image/*" @change="selectDrawing">
            <el-button
              icon="el-icon-picture-outline"
              :disabled="isMemorySubmitted(currentQuestion)"
              @click="$refs.drawingFile.click()">
              上传作图答案
            </el-button>
            <el-button v-if="answers[currentQuestion.id] && !isMemorySubmitted(currentQuestion)" type="text" @click="$set(answers, currentQuestion.id, '')">清除</el-button>
            <img v-if="answers[currentQuestion.id]" :src="answers[currentQuestion.id]" alt="作图答案预览">
            <p class="muted">支持 PNG、JPG，单张不超过 2MB；作图题提交后需人工核对。</p>
          </div>

          <div
            v-if="mode === 'MEMORY' && shouldShowMemoryResult(currentQuestion)"
            class="answer-tip"
            :class="{ correct: isCurrentCorrect, manual: currentQuestion.type === 'DRAWING' }">
            <strong>{{ currentQuestion.type === 'DRAWING' ? '答案已提交，等待人工核对' : (isCurrentCorrect ? '回答正确' : '回答错误') }}</strong>
            <div v-if="currentQuestion.type === 'DRAWING'" class="rich-content" v-html="currentQuestion.correctAnswer" />
            <p v-else>正确答案：{{ currentQuestion.correctAnswer }}</p>
            <div class="rich-content" v-html="currentQuestion.analysis || '暂无解析'" />
          </div>
        </div>

        <div class="answer-actions">
          <el-button :disabled="currentIndex === 0" @click="prev">上一题</el-button>
          <el-button
            v-if="showMemorySubmitButton"
            type="warning"
            :disabled="!isAnswered(currentQuestion)"
            @click="submitMemoryAnswer">
            提交答案
          </el-button>
          <el-button :disabled="currentIndex === questions.length - 1" type="primary" @click="next">下一题</el-button>
          <AiAnswerButton v-if="mode === 'MEMORY'" :question="currentQuestion" />
        </div>
      </div>

      <section v-if="mode === 'MEMORY' && currentQuestion" class="comment-panel">
        <div class="comment-head">
          <div>
            <h3>题目评论</h3>
            <p class="muted">可以记录自己的想法，也可以和其他同学交流。</p>
          </div>
          <el-tag type="info">{{ questionComments.length }} 条</el-tag>
        </div>
        <el-form class="comment-form" @submit.native.prevent>
          <el-input
            v-model="commentForm.content"
            type="textarea"
            :rows="3"
            maxlength="500"
            show-word-limit
            placeholder="写下你的理解、疑问或记忆方法"
          />
          <div class="comment-form-footer">
            <el-radio-group v-model="commentForm.visibility" size="mini">
              <el-radio-button label="PUBLIC">所有人可见</el-radio-button>
              <el-radio-button label="PRIVATE">仅自己可见</el-radio-button>
            </el-radio-group>
            <el-button type="primary" :loading="commentSubmitting" @click="submitComment">发表评论</el-button>
          </div>
        </el-form>
        <div v-loading="commentLoading" class="comment-list">
          <article v-for="comment in questionComments" :key="comment.id" class="comment-item" :class="{ private: comment.visibility === 'PRIVATE' }">
            <div class="comment-avatar">
              <img v-if="comment.avatarUrl" :src="comment.avatarUrl" alt="">
              <span v-else>{{ avatarText(comment.authorName) }}</span>
            </div>
            <div>
              <div class="comment-meta">
                <strong>{{ comment.authorName }}</strong>
                <el-tag size="mini" :type="comment.visibility === 'PRIVATE' ? 'warning' : 'success'">
                  {{ comment.visibility === 'PRIVATE' ? '仅自己可见' : '公开' }}
                </el-tag>
                <span>{{ formatDateTime(comment.createdAt) }}</span>
              </div>
              <p>{{ comment.content }}</p>
              <div v-if="comment.mine" class="comment-actions">
                <el-button type="text" size="mini" @click="toggleCommentVisibility(comment)">
                  {{ comment.visibility === 'PRIVATE' ? '设为公开' : '设为仅自己可见' }}
                </el-button>
                <el-button type="text" size="mini" class="danger-link" @click="removeComment(comment)">删除</el-button>
              </div>
            </div>
          </article>
          <el-empty v-if="!commentLoading && !questionComments.length" description="暂无评论，写下第一条想法吧" />
        </div>
      </section>
    </div>

    <div v-if="record" class="panel result-panel">
      <div class="result-hero">
        <section class="score-summary">
          <div class="score-number" :class="{ excellent: scoreRate >= 80, perfect: isFullScore }">
            <strong>{{ scoreRate }}%</strong>
            <span>得分率</span>
          </div>
          <div class="score-copy">
            <el-tag :type="scoreRate >= 80 ? 'success' : scoreRate >= 60 ? 'warning' : 'info'">{{ certificateTitle }}</el-tag>
            <h2>交卷成功</h2>
            <p>得分 {{ record.score }} / {{ record.totalScore }}，共 {{ wrongQuestions.length }} 道错题。</p>
            <el-progress :percentage="scoreRate" :stroke-width="8" :color="isFullScore ? '#c58a12' : scoreRate >= 80 ? '#b7791f' : '#1f8f8a'" />
            <div class="score-actions">
              <el-button type="primary" icon="el-icon-download" @click="downloadCertificate">下载 PNG 证书</el-button>
              <el-button
                class="ai-score-button"
                icon="el-icon-magic-stick"
                :disabled="!aiEnabled"
                :loading="aiScoreLoading"
                @click="analyzeCurrentExam">
                {{ aiScoreButtonText }}
              </el-button>
              <el-button @click="start">再练一套</el-button>
            </div>
          </div>
        </section>
        <section class="certificate-mini">
          <div class="certificate-icon" :class="{ excellent: scoreRate >= 80, perfect: isFullScore }">
            <i class="el-icon-medal" />
          </div>
          <div>
            <h3>{{ certificateTitle }}已生成</h3>
            <p>证书将以 PNG 图片下载，适合保存或分享。</p>
            <el-button size="mini" @click="certificateVisible = true">预览证书</el-button>
          </div>
        </section>
      </div>
      <el-alert
        v-if="!wrongQuestions.length"
        class="wrong-empty"
        type="success"
        :closable="false"
        title="本次考试没有错题，可以继续查看本卷全部题目的答案和解析。"
      />
      <section v-if="recordRanking && recordRanking.currentRank" class="rank-panel">
        <div class="rank-card primary">
          <span>本次试卷排名</span>
          <strong>第 {{ recordRanking.currentRank }} 名</strong>
          <p>共 {{ recordRanking.currentRankTotal }} 次有效作答参与比较</p>
        </div>
        <div class="rank-card">
          <span>和其他用户比</span>
          <strong>第 {{ recordRanking.userBestRank }} / {{ recordRanking.userBestRankTotal }}</strong>
          <p>按每个用户最好成绩统计，已超过 {{ recordRanking.beatUserCount }} 人</p>
        </div>
        <div class="rank-card">
          <span>和自己的历史比</span>
          <strong>第 {{ recordRanking.attemptNo }} 次作答</strong>
          <p>个人最高 {{ recordRanking.bestScore }} 分，平均 {{ recordRanking.averageScore }} 分</p>
        </div>
      </section>
      <div v-if="recordRanking && recordRanking.history && recordRanking.history.length" class="history-strip">
        <span>个人历次成绩</span>
        <div>
          <button
            v-for="item in recordRanking.history"
            :key="item.id"
            type="button"
            :class="{ current: item.current, best: item.best }">
            {{ item.score }}/{{ item.totalScore }}
            <small>{{ item.current ? '本次' : item.best ? '最好' : formatDateTime(item.submitTime).slice(5, 16) }}</small>
          </button>
        </div>
      </div>
      <div v-if="aiScoreAnalysis" class="analysis-box ai-exam-analysis">
        <span>AI 本次考试分析</span>
        <div>{{ aiScoreAnalysis }}</div>
      </div>
      <template v-if="reviewQuestions.length">
        <div class="wrong-header">
          <div>
            <h3>{{ wrongQuestions.length ? '错题与解析' : '试卷解析' }}</h3>
            <p class="muted">{{ wrongQuestions.length ? '逐题查看错误答案、正确答案和解析，方便回头复盘。' : '本次满分，仍可逐题查看正确答案和解析，巩固知识点。' }}</p>
          </div>
          <el-tag :type="wrongQuestions.length ? 'danger' : 'success'">第 {{ wrongIndex + 1 }} / {{ reviewQuestions.length }} 题</el-tag>
        </div>
        <div class="wrong-card">
          <div class="question-meta">
            <el-tag :type="currentReviewQuestion.manualReview ? 'warning' : (currentReviewQuestion.correct ? 'success' : 'danger')">
              {{ currentReviewQuestion.manualReview ? '待人工核对' : (currentReviewQuestion.correct ? '正确' : '错题') }}
            </el-tag>
            <span class="muted">{{ typeText(currentReviewQuestion.type) }}</span>
          </div>
          <div class="question-title">
            <span>{{ wrongIndex + 1 }}.</span>
            <div class="rich-content" v-html="currentReviewQuestion.title" />
          </div>
          <div v-if="choiceOptions(currentReviewQuestion).length" class="wrong-options">
            <div v-for="option in choiceOptions(currentReviewQuestion)" :key="option.optionKey">
              {{ optionText(option) }}
            </div>
          </div>
          <div class="answer-compare">
            <div class="answer-box wrong-answer">
              <span>你的答案</span>
              <img v-if="isImageAnswer(currentReviewQuestion.userAnswer)" class="answer-image" :src="currentReviewQuestion.userAnswer" alt="你的作图答案">
              <strong v-else>{{ currentReviewQuestion.userAnswer || '未作答' }}</strong>
            </div>
            <div class="answer-box correct-answer">
              <span>{{ currentReviewQuestion.manualReview ? '参考答案' : '正确答案' }}</span>
              <div v-if="currentReviewQuestion.type === 'DRAWING'" class="rich-content" v-html="currentReviewQuestion.correctAnswer" />
              <strong v-else>{{ currentReviewQuestion.correctAnswer }}</strong>
            </div>
          </div>
          <div class="analysis-box">
            <span>解析</span>
            <div class="rich-content" v-html="currentReviewQuestion.analysis || '暂无解析'" />
          </div>
          <div class="answer-actions">
            <el-button :disabled="wrongIndex === 0" @click="wrongIndex -= 1">上一题</el-button>
            <el-button
              v-if="wrongQuestions.length"
              :type="currentWrongQuestion.addedToWrongBook ? 'success' : 'warning'"
              :disabled="currentWrongQuestion.addedToWrongBook"
              @click="addCurrentWrongToBook">
              {{ currentWrongQuestion.addedToWrongBook ? '已加入错题本' : '加入错题本' }}
            </el-button>
            <el-button :disabled="wrongIndex === reviewQuestions.length - 1" type="primary" @click="wrongIndex += 1">下一题</el-button>
            <AiAnswerButton v-if="wrongQuestions.length" :question="currentWrongQuestionForAi" />
          </div>
        </div>
        <div class="wrong-index-list">
          <button
            v-for="(item, index) in reviewQuestions"
            :key="item.questionId"
            class="question-index"
            :class="{ active: index === wrongIndex, wrong: !item.correct, correct: item.correct }"
            @click="wrongIndex = index">
            {{ index + 1 }}
          </button>
        </div>
      </template>
    </div>

    <el-dialog :visible.sync="overviewVisible" title="全部题目" width="720px">
      <div class="question-overview">
        <button
          v-for="(question, index) in questions"
          :key="question.id"
          class="question-index"
          :class="{ active: index === currentIndex, answered: isAnswered(question) }"
          @click="jumpTo(index)">
          {{ index + 1 }}
        </button>
      </div>
      <el-table :data="questions" max-height="300" style="margin-top:16px">
        <el-table-column label="序号" width="70">
          <template slot-scope="{ $index }">{{ $index + 1 }}</template>
        </el-table-column>
        <el-table-column label="题目" min-width="260">
          <template slot-scope="{ row }">{{ plainText(row.title) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template slot-scope="{ row }">
            <el-tag :type="isAnswered(row) ? 'success' : 'info'">{{ isAnswered(row) ? '已答' : '未答' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90">
          <template slot-scope="{ $index }">
            <el-button type="text" @click="jumpTo($index)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog :visible.sync="certificateVisible" title="证书预览" width="520px">
      <section class="certificate-card preview" :class="{ excellent: scoreRate >= 80, perfect: isFullScore }">
        <div class="certificate-seal">{{ scoreRate }}%</div>
        <div class="certificate-kicker">{{ certificateKicker }}</div>
        <h2>{{ certificateTitle }}</h2>
        <p class="certificate-name">{{ studentName }}</p>
        <p class="certificate-copy">完成《{{ currentPaperName }}》测评</p>
        <div class="certificate-score">得分 {{ record && record.score }} / {{ record && record.totalScore }}</div>
        <div class="certificate-footer">
          <div><span>颁发机构</span><strong>智能题库</strong></div>
          <div><span>签发日期</span><strong>{{ certificateDate }}</strong></div>
        </div>
      </section>
      <span slot="footer">
        <el-button @click="certificateVisible = false">关闭</el-button>
        <el-button type="primary" icon="el-icon-download" @click="downloadCertificate">下载 PNG 证书</el-button>
      </span>
    </el-dialog>

    <el-dialog :visible.sync="recordVisible" :title="recordDialogTitle" width="86%" class="exam-record-dialog">
      <div class="record-toolbar">
        <span class="muted">共 {{ currentPaperRecords.length }} 条记录</span>
        <el-button
          type="danger"
          plain
          size="mini"
          :disabled="!currentPaperRecords.length"
          @click="clearCurrentPaperRecords">
          {{ recordPaper ? '清空本卷记录' : '一键清空模考记录' }}
        </el-button>
      </div>
      <div class="record-layout">
        <div class="record-list">
          <el-table v-if="currentPaperRecords.length" class="record-table" :data="currentPaperRecords" max-height="52vh">
            <el-table-column label="序号" width="68">
              <template slot-scope="{ $index }">{{ $index + 1 }}</template>
            </el-table-column>
            <el-table-column label="试卷名称" min-width="170" show-overflow-tooltip>
              <template slot-scope="{ row }">{{ row.paperName || '-' }}</template>
            </el-table-column>
            <el-table-column label="得分" width="100">
              <template slot-scope="{ row }">
                <strong>{{ row.score || 0 }}</strong> / {{ row.totalScore || 0 }}
              </template>
            </el-table-column>
            <el-table-column label="正确率" width="88">
              <template slot-scope="{ row }">{{ recordScoreRate(row) }}%</template>
            </el-table-column>
            <el-table-column label="排名" width="118">
              <template slot-scope="{ row }">{{ rankText(row.ranking) }}</template>
            </el-table-column>
            <el-table-column label="个人历史" min-width="150" show-overflow-tooltip>
              <template slot-scope="{ row }">{{ personalCompareText(row.ranking) }}</template>
            </el-table-column>
            <el-table-column label="提交时间" width="168">
              <template slot-scope="{ row }">{{ formatDateTime(row.submitTime) }}</template>
            </el-table-column>
            <el-table-column label="耗时" width="92">
              <template slot-scope="{ row }">{{ durationText(row.durationSeconds) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="118" align="center">
              <template slot-scope="{ row }">
                <el-button type="text" @click="loadRecordReview(row)">复习</el-button>
                <el-button type="text" class="danger-link" @click="deleteRecord(row)">清除</el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-else class="record-empty" description="暂无考试记录" />
        </div>
        <div v-if="recordReviewDetails.length" class="record-review">
          <div class="record-review-head">
            <div>
              <h3>{{ recordReviewTitle }}</h3>
              <p class="muted">查看本次考试的作答、正确答案和解析。</p>
            </div>
            <el-tag>第 {{ recordReviewIndex + 1 }} / {{ recordReviewDetails.length }} 题</el-tag>
          </div>
          <section v-if="recordReviewRanking && recordReviewRanking.currentRank" class="rank-panel compact">
            <div class="rank-card primary">
              <span>本次排名</span>
              <strong>第 {{ recordReviewRanking.currentRank }} 名</strong>
              <p>共 {{ recordReviewRanking.currentRankTotal }} 次作答</p>
            </div>
            <div class="rank-card">
              <span>个人历史</span>
              <strong>{{ recordReviewRanking.attemptNo }} / {{ recordReviewRanking.totalAttempts }}</strong>
              <p>最高 {{ recordReviewRanking.bestScore }} 分，平均 {{ recordReviewRanking.averageScore }} 分</p>
            </div>
          </section>
          <div v-if="recordReviewRanking && recordReviewRanking.history && recordReviewRanking.history.length" class="history-strip compact">
            <span>个人历次成绩</span>
            <div>
              <button
                v-for="item in recordReviewRanking.history"
                :key="item.id"
                type="button"
                :class="{ current: item.current, best: item.best }">
                {{ item.score }}/{{ item.totalScore }}
                <small>{{ item.current ? '本次' : item.best ? '最好' : formatDateTime(item.submitTime).slice(5, 16) }}</small>
              </button>
            </div>
          </div>
          <div class="record-review-card">
            <div class="question-title">
              <span>{{ recordReviewIndex + 1 }}.</span>
              <div class="rich-content" v-html="currentRecordReview.title" />
            </div>
            <div class="answer-compare">
              <div class="answer-box" :class="currentRecordReview.correct ? 'correct-answer' : 'wrong-answer'">
                <span>你的答案</span>
                <img v-if="isImageAnswer(currentRecordReview.userAnswer)" class="answer-image" :src="currentRecordReview.userAnswer" alt="你的作图答案">
                <strong v-else>{{ currentRecordReview.userAnswer || '未作答' }}</strong>
              </div>
              <div class="answer-box correct-answer">
                <span>{{ currentRecordReview.manualReview ? '参考答案' : '正确答案' }}</span>
                <div v-if="currentRecordReview.type === 'DRAWING'" class="rich-content" v-html="currentRecordReview.correctAnswer" />
                <strong v-else>{{ currentRecordReview.correctAnswer }}</strong>
              </div>
            </div>
            <div class="analysis-box">
              <span>解析</span>
              <div class="rich-content" v-html="currentRecordReview.analysis || '暂无解析'" />
            </div>
            <div class="answer-actions">
              <el-button :disabled="recordReviewIndex === 0" @click="recordReviewIndex -= 1">上一题</el-button>
              <el-button :disabled="recordReviewIndex === recordReviewDetails.length - 1" type="primary" @click="recordReviewIndex += 1">下一题</el-button>
            </div>
          </div>
        </div>
      </div>
      <span slot="footer">
        <el-button @click="recordVisible=false">关闭</el-button>
      </span>
    </el-dialog>

  </div>
</template>

<script>
import AiAnswerButton from '../../components/AiAnswerButton.vue'
import { addWrongQuestion, clearExamRecords, deleteExamRecord, deleteQuestionComment, fetchAiScoreAnalysis, fetchExamRecords, fetchExamReview, fetchExamTaskReview, fetchPapers, fetchQuestionComments, saveExamTaskDraft, saveQuestionComment, startExam, startExamTask, submitExam, submitExamTask, updateQuestionCommentVisibility } from '../../api'
import { ensureAiReady } from '../../utils/aiAccess'
import { questionTypeText } from '../../utils/dicts'
import { formatDateTime } from '../../utils/date'

export default {
  components: { AiAnswerButton },
  data() {
    return {
      papers: [],
      searchKeyword: '',
      paperId: null,
      activeTaskId: null,
      examRecordId: null,
      questions: [],
      answers: {},
      memorySubmittedAnswers: {},
      currentIndex: 0,
      mode: 'EXAM',
      overviewVisible: false,
      certificateVisible: false,
      record: null,
      wrongQuestions: [],
      answerDetails: [],
      wrongIndex: 0,
      paperNameAtStart: '',
      aiScoreLoading: false,
      aiScoreAnalysis: '',
      remainingSeconds: 0,
      examDurationSeconds: 0,
      examTimer: null,
      draftTimer: null,
      submitting: false,
      examRecords: [],
      recordVisible: false,
      recordPaper: null,
      recordReviewTitle: '',
      recordReviewDetails: [],
      recordReviewIndex: 0,
      recordRanking: null,
      recordReviewRanking: null,
      questionComments: [],
      commentForm: {
        content: '',
        visibility: 'PUBLIC'
      },
      commentLoading: false,
      commentSubmitting: false
    }
  },
  computed: {
    filteredPapers() {
      const keyword = this.searchKeyword.trim().toLowerCase()
      const enabledPapers = this.papers.filter(paper => paper.status === 1)
      if (!keyword) return enabledPapers
      return enabledPapers.filter(paper => {
        const name = (paper.name || '').toLowerCase()
        return name.includes(keyword)
      })
    },
    currentQuestion() {
      return this.questions[this.currentIndex]
    },
    progress() {
      if (!this.questions.length) return 0
      const answered = this.questions.filter(question => this.isAnswered(question)).length
      return Math.round(answered * 100 / this.questions.length)
    },
    isCurrentCorrect() {
      if (!this.currentQuestion) return false
      return this.answerMatches(
        this.currentQuestion.type,
        this.currentQuestion.correctAnswer,
        this.getAnswerValue(this.currentQuestion)
      )
    },
    showMemorySubmitButton() {
      return this.mode === 'MEMORY' &&
        this.currentQuestion &&
        ['MULTIPLE', 'FILL', 'CALCULATION', 'DRAWING'].includes(this.currentQuestion.type) &&
        !this.isMemorySubmitted(this.currentQuestion)
    },
    currentWrongQuestion() {
      return this.wrongQuestions[this.wrongIndex] || {}
    },
    reviewQuestions() {
      return this.wrongQuestions.length ? this.wrongQuestions : this.answerDetails
    },
    currentReviewQuestion() {
      return this.reviewQuestions[this.wrongIndex] || {}
    },
    currentWrongQuestionForAi() {
      return { id: this.currentWrongQuestion.questionId }
    },
    scoreRate() {
      if (!this.record || !this.record.totalScore) return 0
      return Math.round(this.record.score * 100 / this.record.totalScore)
    },
    isFullScore() {
      return !!this.record && this.record.totalScore > 0 && Number(this.record.score) === Number(this.record.totalScore)
    },
    certificateTitle() {
      if (this.isFullScore) return '满分证书'
      if (this.scoreRate >= 90) return '卓越证书'
      if (this.scoreRate >= 80) return '优秀证书'
      if (this.scoreRate >= 60) return '完成证书'
      return '学习证明'
    },
    certificateKicker() {
      if (this.isFullScore) return 'PERFECT SCORE'
      return this.scoreRate >= 80 ? 'EXCELLENT PERFORMANCE' : 'COMPLETION CERTIFICATE'
    },
    aiEnabled() {
      const user = this.$store.state.user || {}
      return user.aiEnabled === 1 || user.aiEnabled === true
    },
    aiScoreButtonText() {
      if (this.aiScoreLoading) return 'AI 正在分析'
      return this.aiEnabled ? 'AI 分析本次考试' : 'AI 分析未授权'
    },
    studentName() {
      return (this.$store.state.user && (this.$store.state.user.realName || this.$store.state.user.username)) || '考生'
    },
    currentPaperName() {
      if (this.paperNameAtStart) return this.paperNameAtStart
      const paper = this.papers.find(item => item.id === this.paperId)
      return paper ? paper.name : '模拟考试'
    },
    certificateDate() {
      return new Date().toLocaleDateString()
    },
    remainingTimeText() {
      const seconds = Math.max(0, this.remainingSeconds)
      const hours = Math.floor(seconds / 3600)
      const minutes = Math.floor((seconds % 3600) / 60)
      const rest = seconds % 60
      const pad = value => String(value).padStart(2, '0')
      return `${pad(hours)}:${pad(minutes)}:${pad(rest)}`
    },
    recordDialogTitle() {
      return this.recordPaper ? `${this.recordPaper.name} - 模考记录` : '模考记录'
    },
    currentPaperRecords() {
      if (!this.recordPaper) return this.examRecords
      return this.examRecords.filter(record => Number(record.paperId) === Number(this.recordPaper.id))
    },
    currentRecordReview() {
      return this.recordReviewDetails[this.recordReviewIndex] || {}
    },
    currentBankId() {
      return this.$store.state.currentBankId
    }
  },
  beforeDestroy() {
    this.clearExamTimer()
    this.clearDraftTimer()
  },
  async created() {
    if (this.$route.query.taskId) {
      this.activeTaskId = Number(this.$route.query.taskId)
      this.mode = 'EXAM'
      if (this.$route.query.reviewId) {
        await this.loadTaskReview(Number(this.$route.query.reviewId))
      } else {
        await this.startTaskExam()
      }
    } else {
      await this.loadHomeData()
    }
  },
  watch: {
    currentBankId() {
      this.backToPaperList()
      this.loadHomeData()
    },
    currentIndex() {
      this.loadCurrentQuestionComments()
    },
    mode() {
      this.loadCurrentQuestionComments()
    },
    answers: {
      deep: true,
      handler() {
        this.scheduleDraftSave()
      }
    }
  },
  methods: {
    async loadHomeData() {
      if (!this.currentBankId) {
        this.papers = []
        this.examRecords = []
        this.paperId = null
        return
      }
      const [papers, records] = await Promise.all([fetchPapers({ bankId: this.currentBankId }), fetchExamRecords()])
      this.papers = papers.filter(paper => paper.status === 1)
      this.examRecords = records
      if (this.papers[0]) this.paperId = this.papers[0].id
    },
    paperQuestionCount(paper) {
      return (paper.questionIds || []).length
    },
    startPaper(paper, mode) {
      this.paperId = paper.id
      this.mode = mode
      this.start()
    },
    backToPaperList() {
      const fromTask = !!this.activeTaskId
      this.clearExamTimer()
      this.clearDraftTimer()
      this.examRecordId = null
      this.questions = []
      this.answers = {}
      this.memorySubmittedAnswers = {}
      this.currentIndex = 0
      this.record = null
      this.wrongQuestions = []
      this.answerDetails = []
      this.wrongIndex = 0
      this.aiScoreAnalysis = ''
      this.recordRanking = null
      this.questionComments = []
      this.commentForm.content = ''
      this.activeTaskId = null
      if (fromTask) {
        this.$router.push('/student/tasks')
      }
    },
    async openPaperRecords(paper) {
      this.examRecords = await fetchExamRecords()
      this.recordPaper = paper
      this.recordReviewTitle = ''
      this.recordReviewDetails = []
      this.recordReviewIndex = 0
      this.recordReviewRanking = null
      this.recordVisible = true
    },
    async loadRecordReview(row) {
      const result = await fetchExamReview(row.id)
      this.recordReviewTitle = `${result.paperName || row.paperName || '模拟考试'}：得分 ${row.score || 0} / ${row.totalScore || 0}`
      this.recordReviewDetails = result.details || []
      this.recordReviewIndex = 0
      this.recordReviewRanking = result.ranking || row.ranking || null
    },
    async deleteRecord(row) {
      await this.$confirm('确认清除这条模考记录吗？清除后对应的历史作答也会删除。', '清除确认', { type: 'warning' })
      await deleteExamRecord(row.id)
      this.examRecords = await fetchExamRecords()
      if (this.recordReviewDetails.length && this.recordReviewTitle.includes(row.paperName || '')) {
        this.recordReviewTitle = ''
        this.recordReviewDetails = []
        this.recordReviewIndex = 0
        this.recordReviewRanking = null
      }
      this.$message.success('已清除模考记录')
    },
    async clearCurrentPaperRecords() {
      const message = this.recordPaper
        ? `确认清空《${this.recordPaper.name}》的所有模考记录吗？`
        : '确认一键清空所有模考记录吗？'
      await this.$confirm(`${message} 清除后对应的历史作答也会删除。`, '清除确认', { type: 'warning' })
      if (this.recordPaper) {
        const ids = this.currentPaperRecords.map(item => item.id)
        await Promise.all(ids.map(id => deleteExamRecord(id)))
      } else {
        await clearExamRecords()
      }
      this.examRecords = await fetchExamRecords()
      this.recordReviewTitle = ''
      this.recordReviewDetails = []
      this.recordReviewIndex = 0
      this.recordReviewRanking = null
      this.$message.success('已清空模考记录')
    },
    durationText(seconds) {
      const value = Number(seconds || 0)
      if (!value) return '-'
      const hours = Math.floor(value / 3600)
      const minutes = Math.floor((value % 3600) / 60)
      const rest = value % 60
      if (hours > 0) return `${hours}时${minutes}分${rest}秒`
      return `${minutes}分${rest}秒`
    },
    recordScoreRate(row) {
      if (!row || !row.totalScore) return 0
      return Math.round(Number(row.score || 0) * 100 / Number(row.totalScore))
    },
    rankText(ranking) {
      if (!ranking || !ranking.currentRank) return '-'
      return `第 ${ranking.currentRank} / ${ranking.currentRankTotal} 名`
    },
    personalCompareText(ranking) {
      if (!ranking || !ranking.totalAttempts) return '-'
      const previous = ranking.previousScore === null || ranking.previousScore === undefined ? '无上次' : `上次 ${ranking.previousScore} 分`
      return `第 ${ranking.attemptNo} 次，${previous}`
    },
    formatDateTime,
    async start() {
      if (this.activeTaskId) {
        await this.startTaskExam()
        return
      }
      if (!this.paperId) {
        this.$message.warning('暂无可用试卷')
        return
      }
      this.clearExamTimer()
      this.examRecordId = null
      const data = await startExam(this.paperId)
      this.examRecordId = data.examRecordId
      this.questions = data.questions
      this.answers = {}
      this.memorySubmittedAnswers = {}
      this.currentIndex = 0
      const paper = this.papers.find(item => item.id === this.paperId)
      this.paperNameAtStart = paper ? paper.name : '模拟考试'
      this.questions.forEach(question => {
        this.$set(this.answers, question.id, question.type === 'MULTIPLE' ? [] : '')
      })
      this.record = null
      this.wrongQuestions = []
      this.answerDetails = []
      this.wrongIndex = 0
      this.aiScoreAnalysis = ''
      this.recordRanking = null
      this.setupExamTimer(paper)
      this.loadCurrentQuestionComments()
    },
    async startTaskExam() {
      this.clearExamTimer()
      this.clearDraftTimer()
      const data = await startExamTask(this.activeTaskId)
      this.examRecordId = data.examRecordId
      this.paperId = data.paperId
      this.questions = data.questions || []
      this.answers = {}
      this.memorySubmittedAnswers = {}
      this.currentIndex = 0
      this.paperNameAtStart = data.taskName || '考试任务'
      this.questions.forEach(question => {
        const draft = data.draftAnswers ? data.draftAnswers[question.id] : ''
        this.$set(this.answers, question.id, question.type === 'MULTIPLE'
          ? (draft ? String(draft).split(',').filter(Boolean) : [])
          : (draft || ''))
      })
      this.record = null
      this.wrongQuestions = []
      this.answerDetails = []
      this.wrongIndex = 0
      this.aiScoreAnalysis = ''
      this.recordRanking = null
      this.setupExamTimer(null, Number(data.remainingSeconds || 0))
    },
    async loadTaskReview(recordId) {
      const result = await fetchExamTaskReview(recordId)
      this.examRecordId = null
      this.record = result.record
      this.paperNameAtStart = result.paperName || '考试任务'
      this.answerDetails = result.details || []
      this.wrongQuestions = this.answerDetails
        .filter(item => !item.correct && !item.manualReview)
        .map(item => ({ ...item, addedToWrongBook: false }))
      this.wrongIndex = 0
      this.recordRanking = null
    },
    async loadCurrentQuestionComments() {
      if (this.mode !== 'MEMORY' || !this.currentQuestion || !this.currentQuestion.id) {
        this.questionComments = []
        return
      }
      const questionId = this.currentQuestion.id
      this.commentLoading = true
      try {
        const comments = await fetchQuestionComments(questionId)
        if (this.currentQuestion && this.currentQuestion.id === questionId && this.mode === 'MEMORY') {
          this.questionComments = comments || []
        }
      } finally {
        this.commentLoading = false
      }
    },
    async submitComment() {
      if (!this.currentQuestion || !this.currentQuestion.id) return
      const content = (this.commentForm.content || '').trim()
      if (!content) {
        this.$message.warning('请输入评论内容')
        return
      }
      this.commentSubmitting = true
      try {
        const comment = await saveQuestionComment({
          questionId: this.currentQuestion.id,
          content,
          visibility: this.commentForm.visibility
        })
        this.questionComments = [comment].concat(this.questionComments || [])
        this.commentForm.content = ''
        this.$message.success('评论已发布')
      } finally {
        this.commentSubmitting = false
      }
    },
    async toggleCommentVisibility(comment) {
      const nextVisibility = comment.visibility === 'PRIVATE' ? 'PUBLIC' : 'PRIVATE'
      const updated = await updateQuestionCommentVisibility(comment.id, nextVisibility)
      const index = this.questionComments.findIndex(item => item.id === comment.id)
      if (index >= 0) {
        this.$set(this.questionComments, index, updated)
      }
      this.$message.success(nextVisibility === 'PRIVATE' ? '已设为仅自己可见' : '已设为所有人可见')
    },
    async removeComment(comment) {
      await this.$confirm('确认删除这条评论吗？删除后不可恢复。', '删除确认', { type: 'warning' })
      await deleteQuestionComment(comment.id)
      this.questionComments = this.questionComments.filter(item => item.id !== comment.id)
      this.$message.success('评论已删除')
    },
    avatarText(name) {
      return (name || '用').trim().slice(0, 1)
    },
    async submit(auto = false) {
      auto = auto === true
      if (this.submitting) return
      const unanswered = this.questions.filter(question => !this.isAnswered(question)).length
      if (!auto) {
        const message = unanswered > 0
          ? `还有 ${unanswered} 道题未作答，确认交卷吗？`
          : '确认交卷吗？交卷后将不能继续修改答案。'
        await this.$confirm(message, '交卷确认')
      }
      if (auto) {
        this.$message.warning('考试时间已到，系统已自动交卷')
      }
      this.submitting = true
      this.clearDraftTimer()
      const answers = this.questions.map(q => ({
        questionId: q.id,
        userAnswer: Array.isArray(this.answers[q.id]) ? this.answers[q.id].join(',') : this.answers[q.id],
        durationSeconds: 30
      }))
      try {
        const durationSeconds = this.mode === 'EXAM'
          ? Math.max(0, this.examDurationSeconds - this.remainingSeconds)
          : answers.length * 30
        const result = this.activeTaskId
          ? await submitExamTask(this.examRecordId, { answers, durationSeconds })
          : await submitExam(this.examRecordId, { answers, durationSeconds })
        this.clearExamTimer()
        if (result.resultPending) {
          await this.$alert('交卷成功。成绩与题目解析将在本次考试截止后开放。', '已提交')
          this.backToPaperList()
          return
        }
        this.record = result.record
        this.recordRanking = result.ranking || null
        this.wrongQuestions = (result.wrongQuestions || []).map(item => ({ ...item, addedToWrongBook: false }))
        this.answerDetails = result.details || []
        this.wrongIndex = 0
        this.examRecords = await fetchExamRecords()
      } finally {
        this.submitting = false
      }
    },
    setupExamTimer(paper, serverRemainingSeconds) {
      this.clearExamTimer()
      if (this.mode !== 'EXAM') {
        this.remainingSeconds = 0
        this.examDurationSeconds = 0
        return
      }
      const minutes = paper && paper.durationMinutes ? Number(paper.durationMinutes) : 45
      this.examDurationSeconds = serverRemainingSeconds > 0 ? serverRemainingSeconds : Math.max(60, minutes * 60)
      this.remainingSeconds = this.examDurationSeconds
      this.examTimer = window.setInterval(() => {
        if (!this.examRecordId || this.record) {
          this.clearExamTimer()
          return
        }
        if (this.remainingSeconds <= 1) {
          this.remainingSeconds = 0
          this.clearExamTimer()
          this.submit(true)
          return
        }
        if (this.remainingSeconds === 2 && this.activeTaskId) {
          this.clearDraftTimer()
          this.saveTaskDraft()
        }
        this.remainingSeconds -= 1
      }, 1000)
    },
    clearExamTimer() {
      if (this.examTimer) {
        window.clearInterval(this.examTimer)
        this.examTimer = null
      }
    },
    scheduleDraftSave() {
      if (!this.activeTaskId || !this.examRecordId || this.record || this.submitting) return
      this.clearDraftTimer()
      this.draftTimer = window.setTimeout(() => this.saveTaskDraft(), 800)
    },
    clearDraftTimer() {
      if (this.draftTimer) {
        window.clearTimeout(this.draftTimer)
        this.draftTimer = null
      }
    },
    async saveTaskDraft() {
      if (!this.activeTaskId || !this.examRecordId || this.record || this.submitting) return
      const recordId = this.examRecordId
      const answers = this.questions.map(question => ({
        questionId: question.id,
        userAnswer: Array.isArray(this.answers[question.id])
          ? this.answers[question.id].join(',')
          : this.answers[question.id],
        durationSeconds: 0
      }))
      try {
        await saveExamTaskDraft(recordId, { answers })
      } catch (error) {
        // 交卷或截止与草稿请求同时发生时，不打断用户当前操作。
      }
    },
    async analyzeCurrentExam() {
      if (!this.record || !this.record.id) return
      if (!await ensureAiReady(this)) return
      this.aiScoreLoading = true
      try {
        const result = await fetchAiScoreAnalysis(this.record.id)
        this.aiScoreAnalysis = result.analysis
      } finally {
        this.aiScoreLoading = false
      }
    },
    async addCurrentWrongToBook() {
      if (!this.currentWrongQuestion || !this.currentWrongQuestion.questionId) return
      await addWrongQuestion(this.currentWrongQuestion.questionId)
      this.$set(this.currentWrongQuestion, 'addedToWrongBook', true)
      this.$message.success('已加入错题本')
    },
    prev() {
      if (this.currentIndex > 0) this.currentIndex -= 1
    },
    next() {
      if (this.currentIndex < this.questions.length - 1) this.currentIndex += 1
    },
    jumpTo(index) {
      this.currentIndex = index
      this.overviewVisible = false
    },
    isAnswered(question) {
      const answer = this.getAnswerValue(question)
      return Array.isArray(answer) ? answer.length > 0 : !!answer
    },
    getAnswerValue(question) {
      if (!question) return ''
      return this.answers[question.id]
    },
    isMemorySubmitted(question) {
      return !!(question && this.memorySubmittedAnswers[question.id])
    },
    shouldShowMemoryResult(question) {
      if (!question) return false
      if (['MULTIPLE', 'FILL', 'CALCULATION', 'DRAWING'].includes(question.type)) {
        return this.isMemorySubmitted(question)
      }
      return this.isAnswered(question)
    },
    isMemoryAutoLocked(question) {
      return this.mode === 'MEMORY' &&
        question &&
        !['MULTIPLE', 'FILL', 'CALCULATION', 'DRAWING'].includes(question.type) &&
        this.isAnswered(question)
    },
    submitMemoryAnswer() {
      if (!this.currentQuestion) return
      if (!this.isAnswered(this.currentQuestion)) {
        this.$message.warning('请先选择答案')
        return
      }
      this.$set(this.memorySubmittedAnswers, this.currentQuestion.id, true)
    },
    normalizeAnswer(answer) {
      if (!answer) return ''
      const text = Array.isArray(answer) ? answer.join(',') : String(answer)
      return text.split(',').map(item => item.trim()).filter(Boolean).sort().join(',')
    },
    answerMatches(type, correctAnswer, userAnswer) {
      if (type === 'DRAWING') return false
      if (type === 'FILL' || type === 'CALCULATION') {
        const actual = String(userAnswer || '').trim().replace(/\s+/g, ' ').toLowerCase()
        return String(correctAnswer || '').split('||')
          .map(item => item.trim().replace(/\s+/g, ' ').toLowerCase())
          .filter(Boolean)
          .includes(actual)
      }
      return this.normalizeAnswer(userAnswer) === this.normalizeAnswer(correctAnswer)
    },
    isImageAnswer(answer) {
      return typeof answer === 'string' && answer.startsWith('data:image/')
    },
    selectDrawing(event) {
      const file = event.target.files[0]
      event.target.value = ''
      if (!file) return
      if (!file.type.startsWith('image/')) {
        this.$message.error('请选择图片文件')
        return
      }
      if (file.size > 2 * 1024 * 1024) {
        this.$message.error('作图图片不能超过 2MB')
        return
      }
      const reader = new FileReader()
      reader.onload = () => this.$set(this.answers, this.currentQuestion.id, reader.result)
      reader.readAsDataURL(file)
    },
    typeText(type) {
      return questionTypeText(type)
    },
    choiceOptions(question) {
      if (question && question.options && question.options.length) {
        return question.options
      }
      return []
    },
    optionText(option) {
      return option.optionText ? `${option.optionKey}. ${option.optionText}` : option.optionKey
    },
    plainText(html) {
      const div = document.createElement('div')
      div.innerHTML = html || ''
      const text = div.textContent || div.innerText || ''
      return text.length > 80 ? `${text.slice(0, 80)}...` : text
    },
    async downloadCertificate() {
      const svg = this.buildCertificateSvg()
      const blob = new Blob([svg], { type: 'image/svg+xml;charset=utf-8' })
      const url = URL.createObjectURL(blob)
      const image = new Image()
      image.onload = () => {
        const canvas = document.createElement('canvas')
        canvas.width = 900
        canvas.height = 1280
        const context = canvas.getContext('2d')
        context.drawImage(image, 0, 0)
        const link = document.createElement('a')
        link.href = canvas.toDataURL('image/png')
        link.download = `${this.certificateTitle}-${this.currentPaperName}.png`
        link.click()
        URL.revokeObjectURL(url)
      }
      image.onerror = () => {
        URL.revokeObjectURL(url)
        this.$message.error('证书图片生成失败，请重试')
      }
      image.src = url
    },
    buildCertificateSvg() {
      const excellent = this.scoreRate >= 80
      const perfect = this.isFullScore
      const bg = perfect ? '#fff8e7' : excellent ? '#fffaf1' : '#f7fbfb'
      const panel = perfect ? '#fffdf7' : excellent ? '#fffdfa' : '#fbffff'
      const accent = perfect ? '#b77912' : excellent ? '#9f6b16' : '#167f7a'
      const stroke = perfect ? '#f0b429' : excellent ? '#d3a343' : '#7fcac5'
      const soft = perfect ? '#fde7a2' : excellent ? '#f5e2b6' : '#d8f0ee'
      const escapedName = this.escapeXml(this.studentName)
      const escapedPaper = this.escapeXml(this.currentPaperName)
      const escapedTitle = this.escapeXml(this.certificateTitle)
      return `
<svg xmlns="http://www.w3.org/2000/svg" width="900" height="1280" viewBox="0 0 900 1280">
  <rect width="900" height="1280" fill="${bg}"/>
  <rect x="54" y="54" width="792" height="1172" rx="34" fill="${panel}" stroke="${stroke}" stroke-width="8"/>
  <rect x="86" y="86" width="728" height="1108" rx="24" fill="none" stroke="${stroke}" stroke-width="2" opacity="0.55"/>
  <path d="M130 170 H770" stroke="${soft}" stroke-width="2"/>
  <path d="M130 1110 H770" stroke="${soft}" stroke-width="2"/>
  <circle cx="450" cy="245" r="78" fill="${soft}" stroke="${stroke}" stroke-width="7"/>
  <circle cx="450" cy="245" r="50" fill="${panel}" stroke="${stroke}" stroke-width="3"/>
  <text x="450" y="260" text-anchor="middle" font-family="PingFang SC, Microsoft YaHei, Arial" font-size="38" font-weight="700" fill="${accent}">${this.scoreRate}%</text>
  <text x="450" y="384" text-anchor="middle" font-family="PingFang SC, Microsoft YaHei, Arial" font-size="23" fill="${accent}" letter-spacing="6">${this.certificateKicker}</text>
  <text x="450" y="500" text-anchor="middle" font-family="PingFang SC, Microsoft YaHei, Arial" font-size="76" font-weight="700" fill="#182231">${escapedTitle}</text>
  <text x="450" y="620" text-anchor="middle" font-family="PingFang SC, Microsoft YaHei, Arial" font-size="52" font-weight="700" fill="#101828">${escapedName}</text>
  <text x="450" y="716" text-anchor="middle" font-family="PingFang SC, Microsoft YaHei, Arial" font-size="27" fill="#4b5563">完成《${escapedPaper}》测评</text>
  <rect x="270" y="770" width="360" height="78" rx="39" fill="${soft}" opacity="0.8"/>
  <text x="450" y="822" text-anchor="middle" font-family="PingFang SC, Microsoft YaHei, Arial" font-size="36" font-weight="700" fill="${accent}">得分 ${this.record.score} / ${this.record.totalScore}</text>
  <circle cx="670" cy="944" r="72" fill="none" stroke="${stroke}" stroke-width="5" opacity="0.45"/>
  <text x="670" y="936" text-anchor="middle" font-family="PingFang SC, Microsoft YaHei, Arial" font-size="21" font-weight="700" fill="${accent}">智能题库</text>
  <text x="670" y="970" text-anchor="middle" font-family="PingFang SC, Microsoft YaHei, Arial" font-size="18" fill="${accent}">CERTIFIED</text>
  <line x1="150" y1="1044" x2="330" y2="1044" stroke="#9ca3af" stroke-width="2"/>
  <line x1="570" y1="1044" x2="750" y2="1044" stroke="#9ca3af" stroke-width="2"/>
  <text x="240" y="1090" text-anchor="middle" font-family="PingFang SC, Microsoft YaHei, Arial" font-size="22" fill="#4b5563">颁发机构</text>
  <text x="660" y="1090" text-anchor="middle" font-family="PingFang SC, Microsoft YaHei, Arial" font-size="22" fill="#4b5563">签发日期</text>
  <text x="240" y="1130" text-anchor="middle" font-family="PingFang SC, Microsoft YaHei, Arial" font-size="26" font-weight="700" fill="#1f2937">智能题库</text>
  <text x="660" y="1130" text-anchor="middle" font-family="PingFang SC, Microsoft YaHei, Arial" font-size="26" font-weight="700" fill="#1f2937">${this.escapeXml(this.certificateDate)}</text>
</svg>`.trim()
    },
    escapeXml(text) {
      return String(text).replace(/[<>&"']/g, char => ({
        '<': '&lt;',
        '>': '&gt;',
        '&': '&amp;',
        '"': '&quot;',
        "'": '&apos;'
      }[char]))
    }
  }
}
</script>

<style scoped>
.exam-home {
  display: grid;
  gap: 18px;
}
.exam-search {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 12px;
  padding: 12px;
  background: #fff;
  border: 1px solid #e8edf3;
  border-radius: 8px;
}
.exam-home-header {
  align-items: center;
  display: flex;
  justify-content: space-between;
  gap: 16px;
}
.exam-home-header .page-title {
  margin-bottom: 6px;
}
.exam-home-header .muted {
  margin: 0;
}
.paper-grid {
  display: grid;
  gap: 16px;
}
.paper-card {
  background: #fff;
  border: 1px solid #e8edf3;
  border-radius: 8px;
  box-shadow: 0 10px 24px rgba(15, 23, 42, 0.04);
  display: grid;
  gap: 14px;
  padding: 22px 24px 16px;
}
.paper-card h3 {
  color: #1f2937;
  font-size: 20px;
  margin: 0 0 12px;
}
.paper-card p {
  color: #7a8798;
  font-weight: 700;
  line-height: 1.6;
  margin: 0;
}
.paper-actions {
  border-top: 1px solid #eef2f7;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.paper-actions button {
  background: transparent;
  border: 0;
  border-right: 1px solid #eef2f7;
  color: #5f6f86;
  cursor: pointer;
  font-size: 15px;
  font-weight: 700;
  min-height: 48px;
}
.paper-actions button:last-child {
  border-right: 0;
}
.paper-actions button:hover {
  color: #1f8f8a;
}
.paper-actions button.primary {
  color: #2f95ee;
}
.record-layout {
  display: grid;
  gap: 16px;
}
.record-toolbar {
  align-items: center;
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}
.danger-link.el-button--text {
  color: #f56c6c;
}
.danger-link.el-button--text:hover,
.danger-link.el-button--text:focus {
  color: #dd3b3b;
}
.exam-record-dialog ::v-deep .el-dialog {
  max-width: 1180px;
}
.exam-record-dialog ::v-deep .el-dialog__body {
  overflow-x: hidden;
}
.record-list {
  border: 1px solid #e8edf3;
  border-radius: 8px;
  overflow: hidden;
}
.record-table ::v-deep .el-table__fixed,
.record-table ::v-deep .el-table__fixed-right {
  box-shadow: none;
}
.record-table ::v-deep .el-button + .el-button {
  margin-left: 8px;
}
.record-empty {
  min-height: 220px;
}
.record-review {
  border: 1px solid #dceeea;
  border-radius: 8px;
  padding: 16px;
  background: #fbfdfd;
}
.record-review-head {
  align-items: flex-start;
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 12px;
}
.record-review-head h3 {
  margin: 0 0 6px;
}
.record-review-card {
  background: #fff;
  border: 1px solid #e8edf3;
  border-radius: 8px;
  padding: 16px;
}
.rank-panel {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin: 16px 0;
}
.rank-panel.compact {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin-top: 0;
}
.rank-card {
  background: linear-gradient(180deg, #ffffff 0%, #f8fbfd 100%);
  border: 1px solid #e1eaf2;
  border-radius: 8px;
  padding: 14px 16px;
}
.rank-card.primary {
  background: linear-gradient(135deg, #eefcf9 0%, #f7fbff 100%);
  border-color: #a9ded8;
}
.rank-card span {
  color: #7a8798;
  display: block;
  font-size: 13px;
  font-weight: 700;
  margin-bottom: 8px;
}
.rank-card strong {
  color: #162033;
  display: block;
  font-size: 22px;
  margin-bottom: 6px;
}
.rank-card.primary strong {
  color: #168f8a;
}
.rank-card p {
  color: #68778c;
  line-height: 1.5;
  margin: 0;
}
.history-strip {
  background: #fff;
  border: 1px solid #e8edf3;
  border-radius: 8px;
  margin: -4px 0 16px;
  padding: 12px 14px;
}
.history-strip.compact {
  margin-top: -4px;
}
.history-strip > span {
  color: #7a8798;
  display: block;
  font-size: 13px;
  font-weight: 700;
  margin-bottom: 10px;
}
.history-strip > div {
  display: flex;
  gap: 8px;
  overflow-x: auto;
  padding-bottom: 2px;
}
.history-strip button {
  background: #f8fafc;
  border: 1px solid #dbe5ee;
  border-radius: 8px;
  color: #334155;
  flex: 0 0 auto;
  font-weight: 700;
  min-width: 86px;
  padding: 8px 10px;
}
.history-strip button.current {
  background: #e7faf6;
  border-color: #8bd8cf;
  color: #168f8a;
}
.history-strip button.best {
  background: #fff8e6;
  border-color: #f1c36d;
  color: #b77912;
}
.history-strip small {
  color: #7a8798;
  display: block;
  font-size: 12px;
  font-weight: 600;
  margin-top: 4px;
}
.exam-header {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 18px;
  align-items: center;
}
.exam-actions {
  display: flex;
  gap: 10px;
}
.exam-progress-block {
  align-items: center;
  display: grid;
  gap: 14px;
  grid-template-columns: minmax(0, 1fr) auto;
}
.countdown-card {
  align-items: center;
  background: #f6fbfb;
  border: 1px solid #bde5e0;
  border-radius: 8px;
  color: #167f7a;
  display: grid;
  gap: 2px 8px;
  grid-template-columns: auto auto;
  min-width: 150px;
  padding: 8px 12px;
}
.countdown-card i {
  grid-row: 1 / span 2;
}
.countdown-card span {
  color: #718096;
  font-size: 12px;
  font-weight: 700;
}
.countdown-card strong {
  font-family: Arial, sans-serif;
  font-size: 20px;
  letter-spacing: 0;
}
.countdown-card.warning {
  background: #fff8f0;
  border-color: #f6c289;
  color: #b45309;
}
.ai-paper-box {
  padding: 16px;
  margin-bottom: 8px;
  border: 1px solid #d7ecea;
  border-radius: 8px;
  background: #f6fbfb;
}
.ai-paper-box h3 {
  margin: 0 0 6px;
  color: #183044;
  font-size: 16px;
}
.ai-paper-box p {
  margin: 0 0 14px;
  color: #718096;
  line-height: 1.6;
}
.ai-paper-button {
  width: 100%;
  color: #1f8f8a;
  border-color: #a8ded9;
  background: #f8ffff;
}
.question-card {
  margin-top: 18px;
}
.exam-question-card {
  display: grid;
  grid-template-rows: minmax(0, 1fr) auto;
  min-height: 560px;
  max-height: 680px;
  overflow: hidden;
}
.exam-question-scroll {
  min-height: 0;
  overflow-y: auto;
  padding-right: 8px;
}
.exam-question-scroll::-webkit-scrollbar {
  width: 8px;
}
.exam-question-scroll::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 999px;
}
.exam-question-scroll::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 999px;
}
.comment-panel {
  background: #fff;
  border: 1px solid #e8edf3;
  border-radius: 10px;
  box-shadow: 0 10px 24px rgba(15, 23, 42, 0.04);
  margin-top: 16px;
  padding: 18px;
}
.comment-head {
  align-items: flex-start;
  display: flex;
  gap: 12px;
  justify-content: space-between;
  margin-bottom: 14px;
}
.comment-head h3 {
  color: #1f2937;
  font-size: 18px;
  margin: 0 0 4px;
}
.comment-head p {
  margin: 0;
}
.comment-form {
  background: #f8fbfd;
  border: 1px solid #edf2f7;
  border-radius: 8px;
  padding: 12px;
}
.comment-form-footer {
  align-items: center;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: space-between;
  margin-top: 10px;
}
.comment-list {
  display: grid;
  gap: 12px;
  margin-top: 14px;
  min-height: 70px;
}
.comment-item {
  background: #fff;
  border: 1px solid #e8edf3;
  border-radius: 8px;
  display: grid;
  gap: 12px;
  grid-template-columns: 42px minmax(0, 1fr);
  padding: 12px;
}
.comment-item.private {
  background: #fffaf0;
  border-color: #f5d79b;
}
.comment-avatar {
  align-items: center;
  background: linear-gradient(135deg, #e7faf6, #eef6ff);
  border: 1px solid #c7e7e3;
  border-radius: 50%;
  color: #168f8a;
  display: flex;
  font-weight: 800;
  height: 42px;
  justify-content: center;
  overflow: hidden;
  width: 42px;
}
.comment-avatar img {
  height: 100%;
  object-fit: cover;
  width: 100%;
}
.comment-meta {
  align-items: center;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 6px;
}
.comment-meta strong {
  color: #243044;
}
.comment-meta span {
  color: #8b98aa;
  font-size: 12px;
}
.comment-item p {
  color: #334155;
  line-height: 1.7;
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}
.comment-actions {
  border-top: 1px dashed #e8edf3;
  display: flex;
  gap: 8px;
  margin-top: 10px;
  padding-top: 8px;
}
.question-title {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  margin: 18px 0;
  font-size: 18px;
  font-weight: 700;
}
.question-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}
.result-panel {
  margin-top: 16px;
}
.result-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 16px;
  align-items: center;
  padding: 18px;
  border-radius: 10px;
  background: #f8fbff;
  border: 1px solid #dfeaf1;
}
.score-summary {
  display: flex;
  align-items: center;
  gap: 22px;
}
.score-number {
  min-width: 132px;
  padding: 18px 20px;
  border-radius: 8px;
  background: #e9f6f5;
  border: 1px solid #bfe5e2;
  color: #1f8f8a;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  flex-shrink: 0;
}
.score-number.excellent {
  background: #fff6df;
  border-color: #e9c46a;
  color: #b7791f;
}
.score-number.perfect {
  background: linear-gradient(135deg, #fff7da 0%, #fffdf4 100%);
  border-color: #f0b429;
  box-shadow: 0 14px 34px rgba(197, 138, 18, 0.16);
  color: #b77912;
}
.score-number strong {
  font-size: 42px;
  line-height: 1;
}
.score-number span {
  margin-top: 8px;
  font-size: 14px;
  font-weight: 700;
  color: #64748b;
}
.score-copy h2 {
  margin: 10px 0 6px;
  font-size: 26px;
  color: #1f2937;
}
.score-copy p {
  margin: 0 0 14px;
  color: #64748b;
  font-size: 16px;
}
.score-copy .el-progress {
  max-width: 420px;
  margin-bottom: 16px;
}
.score-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
.ai-score-button.el-button {
  background: linear-gradient(135deg, #f0fffb 0%, #eef6ff 100%);
  border-color: #8bd8cf;
  color: #147a77;
  font-weight: 700;
}
.ai-score-button.el-button:hover,
.ai-score-button.el-button:focus {
  border-color: #1f9a94;
  color: #0f6f6c;
}
.ai-score-button.el-button.is-disabled,
.ai-score-button.el-button.is-disabled:hover,
.ai-score-button.el-button.is-disabled:focus {
  background: #f8fafc;
  border-color: #d8e0ea;
  color: #9aa6b2;
}
.certificate-mini {
  display: flex;
  gap: 14px;
  align-items: center;
  min-height: 132px;
  padding: 16px;
  border: 1px solid #d8e7ee;
  border-radius: 8px;
  background: #fff;
}
.certificate-mini h3 {
  margin: 0 0 6px;
  color: #1f2937;
  font-size: 18px;
}
.certificate-mini p {
  margin: 0 0 12px;
  color: #64748b;
  line-height: 1.5;
}
.certificate-icon {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: #e7f6f5;
  color: #1f8f8a;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 26px;
}
.certificate-icon.excellent {
  background: #fff6df;
  color: #b7791f;
}
.certificate-icon.perfect {
  background: #fff0bd;
  color: #b77912;
  box-shadow: inset 0 0 0 1px rgba(240, 180, 41, 0.35);
}
.certificate-card {
  width: min(100%, 360px);
  min-height: 512px;
  border: 4px solid #7fcac5;
  border-radius: 18px;
  padding: 34px 30px;
  background: linear-gradient(135deg, #fbffff 0%, #edf8f7 100%);
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  position: relative;
  overflow: hidden;
  margin: 0 auto;
  box-shadow: 0 18px 50px rgba(31, 143, 138, 0.14);
}
.certificate-card.preview {
  min-height: 580px;
}
.certificate-card::before {
  content: "";
  position: absolute;
  inset: 16px;
  border: 1px solid rgba(31, 143, 138, 0.28);
  border-radius: 12px;
  pointer-events: none;
}
.certificate-card::after {
  content: "";
  position: absolute;
  right: -72px;
  bottom: -72px;
  width: 210px;
  height: 210px;
  border: 30px solid rgba(31, 143, 138, 0.12);
  border-radius: 50%;
}
.certificate-card.excellent {
  border-color: #d6a84f;
  background: linear-gradient(135deg, #fffdfa 0%, #f7ead1 100%);
  box-shadow: 0 18px 52px rgba(183, 121, 31, 0.18);
}
.certificate-card.perfect {
  border-color: #f0b429;
  background: linear-gradient(135deg, #fffdf7 0%, #ffe9ad 100%);
  box-shadow: 0 20px 56px rgba(197, 138, 18, 0.22);
}
.certificate-card.excellent::after {
  border-color: rgba(183, 121, 31, 0.16);
}
.certificate-card.perfect::after {
  border-color: rgba(197, 138, 18, 0.2);
}
.certificate-card.excellent::before {
  border-color: rgba(183, 121, 31, 0.3);
}
.certificate-card.perfect::before {
  border-color: rgba(197, 138, 18, 0.38);
}
.certificate-seal {
  width: 88px;
  height: 88px;
  border-radius: 50%;
  margin: 10px auto 28px;
  background: #e7f6f5;
  border: 5px solid #7fcac5;
  color: #167f7a;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  font-weight: 800;
}
.certificate-card.excellent .certificate-seal {
  background: #fff2cc;
  border-color: #d6a84f;
  color: #9f6b16;
}
.certificate-card.perfect .certificate-seal {
  background: #fff0bd;
  border-color: #f0b429;
  color: #b77912;
}
.certificate-kicker {
  color: #1f8f8a;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 3px;
  text-transform: uppercase;
  text-align: center;
}
.certificate-card.excellent .certificate-kicker {
  color: #b7791f;
}
.certificate-card.perfect .certificate-kicker {
  color: #b77912;
}
.certificate-card h2 {
  margin: 36px 0 18px;
  font-size: 42px;
  color: #1f2937;
  text-align: center;
}
.certificate-name {
  margin: 0;
  font-size: 28px;
  font-weight: 700;
  color: #111827;
  text-align: center;
}
.certificate-copy {
  margin-top: 28px;
  color: #4b5563;
  font-size: 16px;
  line-height: 1.7;
  text-align: center;
}
.certificate-score {
  margin: 22px auto 0;
  padding: 10px 22px;
  border-radius: 999px;
  background: rgba(31, 143, 138, 0.12);
  color: #167f7a;
  font-size: 20px;
  font-weight: 800;
}
.certificate-card.excellent .certificate-score {
  background: rgba(214, 168, 79, 0.2);
  color: #9f6b16;
}
.certificate-card.perfect .certificate-score {
  background: rgba(240, 180, 41, 0.24);
  color: #b77912;
}
.certificate-footer {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  margin-top: auto;
  color: #6b7280;
  border-top: 1px solid rgba(107, 114, 128, 0.28);
  padding-top: 18px;
}
.certificate-footer div {
  flex: 1;
}
.certificate-footer span {
  display: block;
  font-size: 12px;
  margin-bottom: 6px;
}
.certificate-footer strong {
  display: block;
  color: #1f2937;
  font-size: 15px;
}
.answer-tip {
  margin-top: 16px;
  padding: 14px;
  border: 1px solid #ffd6d6;
  border-radius: 8px;
  background: #fff5f5;
  color: #c53030;
}
.answer-tip.correct {
  border-color: #b7ebcf;
  background: #f0fff8;
  color: #1f8f4d;
}
.answer-tip.manual {
  border-color: #f5d18a;
  background: #fffaf0;
  color: #9a6700;
}
.answer-tip p {
  margin: 8px 0;
}
.wrong-empty {
  margin-top: 16px;
}
.wrong-header {
  margin-top: 22px;
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
}
.wrong-header h3 {
  margin: 0 0 6px;
}
.wrong-header p {
  margin: 0;
}
.wrong-card {
  border: 1px solid #e8edf3;
  border-radius: 8px;
  padding: 18px;
  background: #fff;
}
.answer-compare {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  margin: 16px 0;
}
.answer-box {
  border-radius: 8px;
  padding: 14px;
  border: 1px solid #e8edf3;
}
.answer-box span,
.analysis-box span {
  display: block;
  color: #7a8798;
  margin-bottom: 8px;
}
.answer-box strong {
  font-size: 22px;
}
.hidden-file {
  display: none;
}
.drawing-answer {
  display: grid;
  justify-items: start;
  gap: 10px;
  margin: 14px 0;
}
.drawing-answer img,
.answer-image {
  display: block;
  max-width: 100%;
  max-height: 360px;
  border: 1px solid #dfe7ef;
  border-radius: 6px;
  object-fit: contain;
}
.wrong-answer {
  background: #fff5f5;
  border-color: #ffd6d6;
}
.wrong-answer strong {
  color: #c53030;
}
.correct-answer {
  background: #f0fff8;
  border-color: #b7ebcf;
}
.correct-answer strong {
  color: #1f8f4d;
}
.analysis-box {
  background: #f8fafc;
  border: 1px solid #e8edf3;
  border-radius: 8px;
  padding: 14px;
}
.ai-exam-analysis {
  margin-top: 16px;
  background: linear-gradient(180deg, #ffffff 0%, #fbfdfd 100%);
  border-color: #dceeea;
  color: #2f3f52;
  line-height: 1.8;
  white-space: pre-wrap;
}
.option-list {
  display: grid;
  gap: 12px;
  margin: 12px 0;
}
.option-list .el-radio,
.option-list .el-checkbox {
  line-height: 1.6;
  white-space: normal;
}
.exam-question-card > .answer-actions {
  border-top: 1px solid #eef2f7;
  margin-top: 16px;
  padding-top: 14px;
}
.wrong-options {
  display: grid;
  gap: 8px;
  margin-bottom: 14px;
  color: #5f6f86;
}
.wrong-index-list {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: 14px;
}
.question-overview {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(42px, 1fr));
  gap: 10px;
}
.question-index {
  height: 38px;
  border: 1px solid #d8e0ea;
  border-radius: 6px;
  background: #fff;
  color: #334155;
  cursor: pointer;
}
.question-index.answered {
  border-color: #1f8f8a;
  background: #e7f6f5;
  color: #1f8f8a;
}
.question-index.active {
  background: #1f8f8a;
  color: #fff;
}
.question-index.wrong {
  border-color: #ffd6d6;
  background: #fff5f5;
  color: #c53030;
}
.question-index.wrong.active {
  background: #c53030;
  color: #fff;
}
.question-index.correct {
  border-color: #b7ebcf;
  background: #f0fff8;
  color: #1f8f4d;
}
.question-index.correct.active {
  background: #1f8f4d;
  color: #fff;
}
@media (max-width: 720px) {
  .exam-search,
  .paper-actions {
    grid-template-columns: 1fr;
  }
  .exam-home-header {
    align-items: flex-start;
    flex-direction: column;
  }
  .paper-actions button {
    border-right: 0;
    border-bottom: 1px solid #eef2f7;
  }
  .paper-actions button:last-child {
    border-bottom: 0;
  }
  .exam-header {
    grid-template-columns: 1fr;
  }
  .exam-progress-block {
    grid-template-columns: 1fr;
  }
  .countdown-card {
    width: fit-content;
  }
  .exam-question-card {
    min-height: 500px;
    max-height: 620px;
  }
  .exam-actions {
    flex-wrap: wrap;
  }
  .result-hero,
  .answer-compare,
  .rank-panel,
  .rank-panel.compact {
    grid-template-columns: 1fr;
  }
  .score-summary {
    align-items: flex-start;
    flex-direction: column;
  }
  .score-number {
    width: 100%;
  }
  .wrong-header {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>
