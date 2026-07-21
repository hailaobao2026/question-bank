<template>
  <div class="ai-chat-page">
    <div class="page-head">
      <div>
        <h1>AI 对话</h1>
        <p>可结合本地题库、知识点和公告内容，也可以直接调用大模型回答。</p>
      </div>
      <el-radio-group v-model="sourceType" size="medium">
        <el-radio-button label="MIXED">本地+AI</el-radio-button>
        <el-radio-button label="LOCAL">仅本地</el-radio-button>
        <el-radio-button label="AI">仅AI</el-radio-button>
      </el-radio-group>
    </div>

    <div class="chat-shell">
      <aside class="session-panel">
        <button class="new-session" type="button" @click="newSession">
          <i class="el-icon-edit-outline" />
          新对话
        </button>
        <div v-if="sessions.length" class="session-summary">
          <span>历史对话</span>
          <em>{{ sessions.length }}</em>
        </div>
        <div v-if="sessions.length" class="session-list">
          <div
            v-for="item in sessions"
            :key="item.id"
            class="session-item"
            :class="{ active: currentSession && currentSession.id === item.id }"
            @click="selectSession(item)">
            <div class="session-icon">
              <i class="el-icon-chat-line-round" />
            </div>
            <div class="session-main">
              <div class="session-title">{{ item.title }}</div>
              <div class="session-meta">
                <span>{{ sourceLabel(item.sourceType) }}</span>
                <span>{{ formatTime(item.updatedAt) }}</span>
              </div>
            </div>
            <button class="session-delete" type="button" title="删除对话" @click.stop="removeSession(item)">
              <i class="el-icon-delete" />
            </button>
          </div>
        </div>
        <el-empty v-else description="暂无对话" :image-size="80" />
      </aside>

      <section class="message-panel">
        <div ref="messageList" class="message-list">
          <div v-if="!messages.length" class="empty-chat">
            <div class="empty-icon"><i class="el-icon-chat-dot-round" /></div>
            <h3>开始一次 AI 对话</h3>
            <p>可以问题库知识点、错题复盘方法、公告内容，也可以让 AI 帮你整理学习计划。</p>
            <div class="prompt-grid">
              <button v-for="text in examples" :key="text" type="button" @click="useExample(text)">
                {{ text }}
              </button>
            </div>
          </div>
          <div
            v-for="item in messages"
            :key="item.id || `${item.role}-${item.createdAt}`"
            class="message-row"
            :class="item.role === 'USER' ? 'from-user' : 'from-ai'">
            <div class="avatar">{{ item.role === 'USER' ? '我' : 'AI' }}</div>
            <div class="bubble">
              <div class="message-meta">
                <span>{{ item.role === 'USER' ? '我' : 'AI 助手' }}</span>
                <small>{{ sourceLabel(item.sourceType) }}</small>
              </div>
              <div
                v-if="item.role !== 'USER' && (item.reasoningContent || item.streamPhase === 'reasoning')"
                class="reasoning-panel"
                :class="{ active: item.streaming && item.streamPhase === 'reasoning' }">
                <button
                  class="reasoning-trigger"
                  type="button"
                  :aria-expanded="item.thinkingExpanded ? 'true' : 'false'"
                  @click="toggleThinking(item)">
                  <i v-if="item.streaming && item.streamPhase === 'reasoning'" class="el-icon-loading" />
                  <i v-else class="el-icon-circle-check" />
                  <span>{{ thinkingLabel(item) }}</span>
                  <i
                    v-if="item.reasoningContent"
                    class="reasoning-chevron"
                    :class="[item.thinkingExpanded ? 'el-icon-arrow-up' : 'el-icon-arrow-down']" />
                </button>
                <transition name="reasoning-fold">
                  <div v-if="item.thinkingExpanded && item.reasoningContent" class="reasoning-content">
                    {{ item.reasoningContent }}
                  </div>
                </transition>
              </div>
              <div
                v-if="item.streaming && item.streamPhase === 'connecting'"
                class="message-content stream-placeholder">
                <i class="el-icon-loading" />
                <span class="think-label">Think</span>
                <span>思考中...</span>
              </div>
              <div
                v-if="item.content"
                class="message-content"
                :class="{ markdown: item.role !== 'USER', 'answer-streaming': item.streaming }"
                v-html="renderMessage(item)" />
              <div
                v-else-if="item.streaming && item.streamPhase === 'answer'"
                class="message-content stream-placeholder">
                <i class="el-icon-loading" />
                正在生成回答...
              </div>
            </div>
          </div>
          <div v-if="loading && !hasStreamingAnswer" class="message-row from-ai">
            <div class="avatar">AI</div>
            <div class="bubble thinking">
              <i class="el-icon-loading" />
              正在整理回答...
            </div>
          </div>
        </div>

        <div class="composer">
          <el-input
            v-model="draft"
            type="textarea"
            :rows="3"
            resize="none"
            maxlength="1000"
            show-word-limit
            placeholder="输入问题，Enter 发送，Shift + Enter 换行"
            @keydown.native="handleKeydown" />
          <button class="send-button" type="button" :disabled="loading || !draft.trim()" @click="send">
            <i class="el-icon-s-promotion" />
          </button>
        </div>
      </section>
    </div>
  </div>
</template>

<script>
import {
  createAiChatSession,
  deleteAiChatSession,
  fetchAiChatMessages,
  fetchAiChatSessions,
  streamAiChatMessage
} from '../../api'
import { ensureAiReady } from '../../utils/aiAccess'
import { formatDateTime } from '../../utils/date'

export default {
  data() {
    return {
      sessions: [],
      currentSession: null,
      messages: [],
      draft: '',
      sourceType: 'MIXED',
      loading: false,
      examples: [
        '帮我总结 Java 集合接口的区别',
        '根据本地题库，推荐几个 MySQL 索引复习重点',
        '考试前 7 天怎么安排刷题',
        '解释一下错题应该怎么复盘'
      ]
    }
  },
  async created() {
    await this.loadSessions()
    if (this.sessions.length) {
      await this.selectSession(this.sessions[0])
    }
  },
  computed: {
    hasStreamingAnswer() {
      return this.messages.some(item => item.streaming)
    }
  },
  methods: {
    async loadSessions() {
      const result = await fetchAiChatSessions()
      this.sessions = Array.isArray(result) ? result : []
    },
    async newSession() {
      const session = await createAiChatSession({ title: '新对话', sourceType: this.sourceType })
      this.sessions.unshift(session)
      this.currentSession = session
      this.messages = []
      this.draft = ''
    },
    async selectSession(session) {
      this.currentSession = session
      this.sourceType = session.sourceType || 'MIXED'
      const result = await fetchAiChatMessages(session.id)
      this.messages = (Array.isArray(result) ? result : []).map(item => ({
        ...item,
        streaming: false,
        streamPhase: 'done',
        thinkingExpanded: false
      }))
      this.scrollToBottom()
    },
    async removeSession(session) {
      await this.$confirm(`确定删除“${session.title}”吗？`, '删除对话', { type: 'warning' })
      await deleteAiChatSession(session.id)
      this.sessions = this.sessions.filter(item => item.id !== session.id)
      if (this.currentSession && this.currentSession.id === session.id) {
        this.currentSession = this.sessions[0] || null
        this.messages = []
        if (this.currentSession) await this.selectSession(this.currentSession)
      }
    },
    useExample(text) {
      this.draft = text
    },
    handleKeydown(event) {
      if (event.key !== 'Enter' || event.shiftKey) return
      event.preventDefault()
      this.send()
    },
    async send() {
      const content = this.draft.trim()
      if (!content || this.loading) return
      if (!await ensureAiReady(this, this.sourceType !== 'LOCAL')) return
      this.loading = true
      const tempUserMessage = {
        id: `temp-${Date.now()}`,
        role: 'USER',
        content,
        sourceType: this.sourceType,
        createdAt: new Date().toISOString()
      }
      this.messages.push(tempUserMessage)
      const tempAssistantMessage = {
        id: `assistant-${Date.now()}`,
        role: 'ASSISTANT',
        content: '',
        sourceType: this.sourceType,
        createdAt: new Date().toISOString(),
        reasoningContent: '',
        thinkingDurationMs: 0,
        thinkingStartedAt: Date.now(),
        thinkingExpanded: true,
        streamPhase: 'connecting',
        streaming: true
      }
      this.messages.push(tempAssistantMessage)
      this.draft = ''
      this.scrollToBottom()
      try {
        let finalAssistantMessage = null
        await streamAiChatMessage({
          sessionId: this.currentSession ? this.currentSession.id : null,
          content,
          sourceType: this.sourceType
        }, event => {
          if (!event || !event.type) return
          if (event.type === 'session') {
            this.currentSession = event.data
            return
          }
          if (event.type === 'user') {
            const index = this.messages.findIndex(item => item.id === tempUserMessage.id)
            if (index >= 0) this.$set(this.messages, index, event.data)
            return
          }
          if (event.type === 'reasoning') {
            tempAssistantMessage.streamPhase = 'reasoning'
            tempAssistantMessage.reasoningContent += event.data || ''
            tempAssistantMessage.thinkingDurationMs = Date.now() - tempAssistantMessage.thinkingStartedAt
            this.scrollToBottom()
            return
          }
          if (event.type === 'content' || event.type === 'token') {
            if (tempAssistantMessage.streamPhase !== 'answer') {
              tempAssistantMessage.streamPhase = 'answer'
              tempAssistantMessage.thinkingDurationMs =
                tempAssistantMessage.thinkingDurationMs || Date.now() - tempAssistantMessage.thinkingStartedAt
              tempAssistantMessage.thinkingExpanded = false
            }
            tempAssistantMessage.content += event.data || ''
            this.scrollToBottom()
            return
          }
          if (event.type === 'done') {
            finalAssistantMessage = event.data
            return
          }
          if (event.type === 'error') {
            throw new Error(event.data || 'AI 流式输出失败')
          }
        })
        const assistantIndex = this.messages.findIndex(item => item.id === tempAssistantMessage.id)
        if (assistantIndex >= 0 && finalAssistantMessage) {
          this.$set(this.messages, assistantIndex, {
            ...finalAssistantMessage,
            reasoningContent: finalAssistantMessage.reasoningContent || tempAssistantMessage.reasoningContent,
            thinkingDurationMs: finalAssistantMessage.thinkingDurationMs || tempAssistantMessage.thinkingDurationMs,
            thinkingExpanded: false,
            streamPhase: 'done',
            streaming: false
          })
        } else {
          tempAssistantMessage.streaming = false
          tempAssistantMessage.streamPhase = 'done'
        }
        await this.loadSessions()
        this.scrollToBottom()
      } catch (error) {
        tempAssistantMessage.streaming = false
        tempAssistantMessage.streamPhase = 'done'
        if (!tempAssistantMessage.content) {
          tempAssistantMessage.content = '回答生成失败，请稍后重试。'
        }
        throw error
      } finally {
        this.loading = false
      }
    },
    scrollToBottom() {
      this.$nextTick(() => {
        const el = this.$refs.messageList
        if (el) el.scrollTop = el.scrollHeight
      })
    },
    sourceLabel(value) {
      if (value === 'LOCAL') return '本地'
      if (value === 'AI') return 'AI'
      return '本地+AI'
    },
    formatTime(value) {
      return formatDateTime(value)
    },
    toggleThinking(item) {
      if (!item.reasoningContent) return
      this.$set(item, 'thinkingExpanded', !item.thinkingExpanded)
    },
    thinkingLabel(item) {
      const seconds = Math.max(1, Math.round((Number(item.thinkingDurationMs) || 0) / 1000))
      return item.streaming && item.streamPhase === 'reasoning'
        ? `正在思考 · ${seconds} 秒`
        : `已思考 ${seconds} 秒`
    },
    renderMessage(item) {
      const content = this.escapeHtml(item.content || '')
      if (item.role === 'USER') return content.replace(/\n/g, '<br>')
      return this.renderMarkdown(content)
    },
    escapeHtml(text) {
      return String(text)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;')
    },
    renderMarkdown(content) {
      const lines = content.replace(/\r\n/g, '\n').split('\n')
      let html = ''
      let listType = ''
      const closeList = () => {
        if (!listType) return
        html += `</${listType}>`
        listType = ''
      }

      lines.forEach(raw => {
        const line = raw.trim()
        if (!line) {
          closeList()
          html += '<p class="md-gap"></p>'
          return
        }
        if (/^---+$/.test(line)) {
          closeList()
          html += '<hr>'
          return
        }

        const heading = line.match(/^(#{1,4})\s+(.+)$/)
        if (heading) {
          closeList()
          const level = Math.min(heading[1].length + 2, 5)
          html += `<h${level}>${this.inlineMarkdown(heading[2])}</h${level}>`
          return
        }

        const ordered = line.match(/^\d+[.)]\s+(.+)$/)
        if (ordered) {
          if (listType !== 'ol') {
            closeList()
            html += '<ol>'
            listType = 'ol'
          }
          html += `<li>${this.inlineMarkdown(ordered[1])}</li>`
          return
        }

        const unordered = line.match(/^[-*]\s+(.+)$/)
        if (unordered) {
          if (listType !== 'ul') {
            closeList()
            html += '<ul>'
            listType = 'ul'
          }
          html += `<li>${this.inlineMarkdown(unordered[1])}</li>`
          return
        }

        closeList()
        html += `<p>${this.inlineMarkdown(line)}</p>`
      })

      closeList()
      return html
    },
    inlineMarkdown(text) {
      return text
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/`([^`]+)`/g, '<code>$1</code>')
    }
  }
}
</script>

<style scoped>
.ai-chat-page {
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 20px;
  height: calc(100vh - 68px);
  min-height: 0;
  padding: 28px 32px;
}
.page-head {
  align-items: center;
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.96), rgba(240, 249, 250, 0.92));
  border: 1px solid #dde7f1;
  border-radius: 16px;
  box-shadow: 0 14px 34px rgba(28, 43, 65, 0.06);
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 18px 20px;
}
.page-head h1 {
  color: #142033;
  font-size: 28px;
  margin: 0 0 8px;
}
.page-head p {
  color: #7b8798;
  font-size: 15px;
  margin: 0;
}
.chat-shell {
  background: #fff;
  border: 1px solid #dde7f1;
  border-radius: 16px;
  box-shadow: 0 18px 42px rgba(28, 43, 65, 0.07);
  display: grid;
  flex: 1;
  grid-template-columns: 280px minmax(0, 1fr);
  min-height: 0;
  overflow: hidden;
}
.session-panel {
  background: linear-gradient(180deg, #fbfdff 0%, #f6f9fc 100%);
  border-right: 1px solid #e4edf5;
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
  padding: 18px 16px;
}
.new-session {
  align-items: center;
  background: #fff;
  border: 1px dashed #3b9cff;
  border-radius: 14px;
  color: #2384e8;
  cursor: pointer;
  display: flex;
  font-weight: 700;
  gap: 8px;
  height: 46px;
  justify-content: center;
  transition: all 0.18s ease;
}
.new-session:hover {
  background: #f3f9ff;
  box-shadow: 0 10px 24px rgba(47, 140, 255, 0.1);
  transform: translateY(-1px);
}
.session-summary {
  align-items: center;
  color: #7f8b9c;
  display: flex;
  font-size: 13px;
  font-weight: 800;
  justify-content: space-between;
  padding: 2px 4px 0;
}
.session-summary em {
  background: #e9f4ff;
  border-radius: 999px;
  color: #2384e8;
  font-style: normal;
  min-width: 24px;
  padding: 2px 8px;
  text-align: center;
}
.session-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  overflow-x: hidden;
  overflow-y: auto;
  padding: 0 2px 6px;
}
.session-item {
  align-items: flex-start;
  background: #fff;
  border: 1px solid #e8f0f8;
  border-radius: 16px;
  box-shadow: 0 8px 20px rgba(28, 43, 65, 0.035);
  cursor: pointer;
  display: flex;
  gap: 10px;
  min-width: 0;
  padding: 12px 10px;
  position: relative;
  transition: all 0.18s ease;
}
.session-item:hover {
  border-color: #b9defd;
  box-shadow: 0 12px 26px rgba(47, 140, 255, 0.11);
  transform: translateY(-1px);
}
.session-item.active {
  background: linear-gradient(135deg, #eef8ff 0%, #f4fbff 100%);
  border-color: #9cd2fb;
  box-shadow: 0 14px 30px rgba(47, 140, 255, 0.14);
}
.session-item.active::before {
  background: linear-gradient(180deg, #168f8a, #2f8cff);
  border-radius: 999px;
  bottom: 14px;
  content: '';
  left: -1px;
  position: absolute;
  top: 14px;
  width: 4px;
}
.session-icon {
  align-items: center;
  background: #edf7ff;
  border-radius: 12px;
  color: #2384e8;
  display: flex;
  flex: 0 0 auto;
  font-size: 16px;
  height: 34px;
  justify-content: center;
  width: 34px;
}
.session-item.active .session-icon {
  background: #dff1ff;
  color: #168f8a;
}
.session-main {
  min-width: 0;
  padding-right: 24px;
}
.session-title {
  color: #1f2d3d;
  display: block;
  font-size: 14px;
  font-weight: 800;
  line-height: 1.45;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  width: 176px;
}
.session-meta {
  align-items: center;
  color: #8a96a7;
  display: flex;
  font-size: 12px;
  gap: 6px;
  margin-top: 7px;
  overflow: hidden;
  white-space: nowrap;
}
.session-meta span:first-child {
  background: #f1f7fd;
  border-radius: 999px;
  color: #53708d;
  flex: 0 0 auto;
  font-weight: 800;
  padding: 1px 7px;
}
.session-meta span:last-child {
  overflow: hidden;
  text-overflow: ellipsis;
}
.session-delete {
  align-items: center;
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid #e4edf5;
  border-radius: 10px;
  color: #9aa6b6;
  cursor: pointer;
  display: flex;
  height: 30px;
  justify-content: center;
  opacity: 0;
  position: absolute;
  right: 8px;
  top: 10px;
  transition: all 0.18s ease;
  width: 30px;
}
.session-item:hover .session-delete,
.session-item.active .session-delete {
  opacity: 1;
}
.session-delete:hover {
  background: #fff1f1;
  border-color: #ffc7c7;
  color: #f56c6c;
}
.message-panel {
  background: #f3f6fb;
  display: flex;
  flex-direction: column;
  height: 100%;
  min-width: 0;
  overflow: hidden;
}
.message-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 28px 36px 22px;
}
.empty-chat {
  align-items: center;
  color: #7b8798;
  display: flex;
  flex-direction: column;
  height: 100%;
  justify-content: center;
  text-align: center;
}
.empty-icon {
  align-items: center;
  background: linear-gradient(135deg, #168f8a, #3b82f6);
  border-radius: 18px;
  color: #fff;
  display: flex;
  font-size: 28px;
  height: 64px;
  justify-content: center;
  margin-bottom: 18px;
  width: 64px;
}
.empty-chat h3 {
  color: #142033;
  font-size: 22px;
  margin: 0 0 8px;
}
.empty-chat p {
  margin: 0 0 22px;
}
.prompt-grid {
  display: grid;
  gap: 10px;
  grid-template-columns: repeat(2, minmax(220px, 1fr));
}
.prompt-grid button {
  background: #fff;
  border: 1px solid #dce7f2;
  border-radius: 10px;
  color: #536070;
  cursor: pointer;
  font-weight: 700;
  padding: 12px 14px;
  text-align: left;
}
.message-row {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  width: 100%;
}
.message-row.from-user {
  flex-direction: row-reverse;
}
.avatar {
  align-items: center;
  background: #e9f4ff;
  border-radius: 50%;
  color: #2384e8;
  display: flex;
  flex: 0 0 auto;
  font-weight: 800;
  height: 42px;
  justify-content: center;
  width: 42px;
}
.from-ai .avatar {
  background: #e7fbf7;
  color: #168f8a;
}
.bubble {
  background: #fff;
  border: 1px solid #e4edf5;
  border-radius: 14px;
  max-width: min(760px, 72%);
  padding: 14px 16px;
}
.from-user .bubble {
  background: #2f9bff;
  border-color: #2f9bff;
  color: #fff;
}
.message-meta {
  align-items: center;
  display: flex;
  gap: 8px;
  font-weight: 800;
  margin-bottom: 8px;
}
.message-meta small {
  border: 1px solid currentColor;
  border-radius: 999px;
  font-size: 12px;
  opacity: 0.72;
  padding: 1px 8px;
}
.message-content {
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
}
.message-content.markdown {
  white-space: normal;
}
.message-content.markdown ::v-deep p {
  margin: 0 0 10px;
}
.message-content.markdown ::v-deep h3,
.message-content.markdown ::v-deep h4,
.message-content.markdown ::v-deep h5 {
  color: #142033;
  font-weight: 900;
  line-height: 1.45;
  margin: 16px 0 10px;
}
.message-content.markdown ::v-deep h3:first-child,
.message-content.markdown ::v-deep h4:first-child,
.message-content.markdown ::v-deep h5:first-child {
  margin-top: 0;
}
.message-content.markdown ::v-deep ul,
.message-content.markdown ::v-deep ol {
  margin: 8px 0 12px 22px;
  padding: 0;
}
.message-content.markdown ::v-deep li {
  margin: 6px 0;
}
.message-content.markdown ::v-deep strong {
  color: #142033;
  font-weight: 900;
}
.message-content.markdown ::v-deep code {
  background: #f1f5f9;
  border-radius: 5px;
  color: #0f766e;
  padding: 2px 6px;
}
.message-content.markdown ::v-deep hr {
  border: 0;
  border-top: 1px solid #e4edf5;
  margin: 14px 0;
}
.message-content.markdown ::v-deep .md-gap {
  height: 4px;
  margin: 0;
}
.reasoning-panel {
  border-left: 2px solid #d7e2ec;
  margin: 2px 0 12px;
  padding-left: 12px;
}
.reasoning-panel.active {
  border-left-color: #56bdb5;
}
.reasoning-trigger {
  align-items: center;
  background: transparent;
  border: 0;
  color: #768395;
  cursor: pointer;
  display: flex;
  font: inherit;
  font-size: 14px;
  font-weight: 700;
  gap: 7px;
  line-height: 28px;
  padding: 0;
}
.reasoning-trigger:focus {
  outline: none;
}
.reasoning-trigger:focus-visible {
  border-radius: 4px;
  outline: 2px solid rgba(22, 143, 138, 0.28);
  outline-offset: 3px;
}
.reasoning-panel.active .reasoning-trigger {
  color: #168f8a;
}
.reasoning-chevron {
  font-size: 12px;
  margin-left: 2px;
}
.reasoning-content {
  color: #788596;
  font-size: 14px;
  line-height: 1.75;
  max-height: 220px;
  overflow-y: auto;
  padding: 8px 14px 4px 2px;
  white-space: pre-wrap;
  word-break: break-word;
}
.reasoning-fold-enter-active,
.reasoning-fold-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}
.reasoning-fold-enter,
.reasoning-fold-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
.answer-streaming::after {
  animation: stream-caret 0.9s steps(2, start) infinite;
  background: #168f8a;
  border-radius: 1px;
  content: '';
  display: inline-block;
  height: 1.05em;
  margin-left: 3px;
  vertical-align: -0.15em;
  width: 2px;
}
@keyframes stream-caret {
  50% {
    opacity: 0;
  }
}
.stream-placeholder {
  align-items: center;
  color: #168f8a;
  display: flex;
  font-weight: 800;
  gap: 8px;
}
.think-label {
  border: 1px solid rgba(22, 143, 138, 0.38);
  border-radius: 999px;
  font-size: 12px;
  letter-spacing: 0;
  line-height: 20px;
  padding: 0 8px;
}
.thinking {
  align-items: center;
  color: #168f8a;
  display: flex;
  font-weight: 800;
  gap: 8px;
}
.composer {
  align-items: center;
  background: #fff;
  border-top: 1px solid #dde7f1;
  display: flex;
  gap: 12px;
  flex: 0 0 auto;
  padding: 14px 22px;
}
.send-button {
  align-items: center;
  background: linear-gradient(135deg, #168f8a, #2f8cff);
  border: 0;
  border-radius: 50%;
  color: #fff;
  cursor: pointer;
  display: flex;
  flex: 0 0 auto;
  font-size: 20px;
  height: 48px;
  justify-content: center;
  width: 48px;
}
.send-button:disabled {
  cursor: not-allowed;
  filter: grayscale(1);
  opacity: 0.55;
}
@media (max-width: 900px) {
  .ai-chat-page {
    height: auto;
    min-height: calc(100vh - 68px);
    padding: 16px;
  }
  .page-head {
    align-items: flex-start;
    flex-direction: column;
    padding: 16px;
  }
  .chat-shell {
    grid-template-columns: 1fr;
  }
  .session-panel {
    border-bottom: 1px solid #e4edf5;
    border-right: 0;
    max-height: 240px;
  }
  .message-list {
    min-height: 420px;
    padding: 18px 14px;
  }
  .bubble {
    max-width: calc(100% - 54px);
  }
  .prompt-grid {
    grid-template-columns: 1fr;
  }
}
</style>
