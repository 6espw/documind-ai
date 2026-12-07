import { useEffect, useState } from 'react'
import { api } from './api'
import Chat from './components/Chat'
import ConversationList from './components/ConversationList'
import DocumentPanel from './components/DocumentPanel'
import Header from './components/Header'
import Icon from './components/Icon'
import OverviewPanel from './components/OverviewPanel'
import Sidebar from './components/Sidebar'
import { translations } from './translations'

function getInitialTheme() {
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
  return localStorage.getItem('theme') || (prefersDark ? 'dark' : 'light')
}

function getSuggestions(documents, selectedIds, language, genericQuestions) {
  const questionLists = documents
    .filter((doc) => selectedIds.includes(doc.id) && doc.overview?.language === language)
    .map((doc) => doc.overview.suggested_questions)

  // Take one question from each document at a time.
  const suggestions = []
  for (let position = 0; position < 4; position += 1) {
    for (const questions of questionLists) {
      if (questions[position]) suggestions.push(questions[position])
    }
  }
  return suggestions.length ? [...new Set(suggestions)].slice(0, 4) : genericQuestions
}

export default function App() {
  const [theme, setTheme] = useState(getInitialTheme)
  const [language, setLanguage] = useState(localStorage.getItem('language') || 'en')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [status, setStatus] = useState(null)
  const [documents, setDocuments] = useState([])
  const [selectedIds, setSelectedIds] = useState([])
  const [activeDocumentId, setActiveDocumentId] = useState(null)
  const [uploads, setUploads] = useState([])
  const [overviewId, setOverviewId] = useState(null)
  const [conversations, setConversations] = useState([])
  const [conversationId, setConversationId] = useState(null)
  const [messages, setMessages] = useState([])
  const [pendingQuestion, setPendingQuestion] = useState(null)
  const [documentsBusy, setDocumentsBusy] = useState(false)
  const [loadingMessages, setLoadingMessages] = useState(false)
  const [error, setError] = useState('')

  const t = translations[language]
  const hasLlm = Boolean(status) && status.llm_provider !== 'offline'
  const chatBusy = pendingQuestion !== null || loadingMessages
  const canAsk = selectedIds.length > 0 && !chatBusy
  const activeDocument = documents.find((doc) => doc.id === activeDocumentId)
  const activeConversation = conversations.find((item) => item.id === conversationId)
  const suggestions =
    hasLlm && selectedIds.length > 0
      ? getSuggestions(documents, selectedIds, language, t.genericQuestions)
      : []

  // Store the original error so it can be shown in either language.
  const showError = (requestError) => setError(requestError.message)

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
    localStorage.setItem('theme', theme)
  }, [theme])

  useEffect(() => {
    document.documentElement.lang = language
    localStorage.setItem('language', language)
  }, [language])

  useEffect(() => {
    async function loadApp() {
      try {
        const [appStatus, savedDocuments, savedConversations] = await Promise.all([
          api.getStatus(),
          api.getDocuments(),
          api.getConversations(),
        ])
        setStatus(appStatus)
        setDocuments(savedDocuments)
        setSelectedIds(
          savedDocuments.filter((doc) => !doc.needs_reindex).map((doc) => doc.id),
        )
        setConversations(savedConversations)
      } catch (loadError) {
        showError(loadError)
      }
    }
    loadApp()
  }, [])

  function replaceDocument(updated) {
    setDocuments((current) => current.map((doc) => (doc.id === updated.id ? updated : doc)))
  }

  function updateUpload(id, changes) {
    setUploads((current) =>
      current.map((upload) => (upload.id === id ? { ...upload, ...changes } : upload)),
    )
  }

  function removeUpload(id) {
    setUploads((current) => current.filter((upload) => upload.id !== id))
  }

  async function createOverview(id) {
    setOverviewId(id)
    try {
      replaceDocument(await api.createOverview(id, language))
    } catch (overviewError) {
      showError(overviewError)
    } finally {
      setOverviewId(null)
    }
  }

  async function uploadDocuments(files) {
    setDocumentsBusy(true)
    setError('')
    const newUploads = files.map((file) => ({
      id: crypto.randomUUID(),
      name: file.name,
      stage: 'waiting',
      file,
    }))
    setUploads((current) => [...current, ...newUploads])

    for (const upload of newUploads) {
      updateUpload(upload.id, { stage: 'indexing' })
      try {
        const uploaded = await api.uploadDocument(upload.file)
        setDocuments((current) => [uploaded, ...current])
        setSelectedIds((current) => [...current, uploaded.id])
        if (hasLlm) {
          updateUpload(upload.id, { stage: 'overview' })
          await createOverview(uploaded.id)
        }
        removeUpload(upload.id)
      } catch (uploadError) {
        updateUpload(upload.id, { stage: 'failed', error: uploadError.message })
      }
    }
    setDocumentsBusy(false)
  }

  async function reindexDocument(id) {
    setDocumentsBusy(true)
    setError('')
    try {
      replaceDocument(await api.reindexDocument(id))
      setSelectedIds((current) => [...current, id])
    } catch (reindexError) {
      showError(reindexError)
    } finally {
      setDocumentsBusy(false)
    }
  }

  async function createOverviewFromPanel(id) {
    setDocumentsBusy(true)
    setError('')
    await createOverview(id)
    setDocumentsBusy(false)
  }

  async function deleteDocument(id) {
    if (!window.confirm(t.confirmDeleteDocument)) return
    try {
      await api.deleteDocument(id)
      setDocuments((current) => current.filter((doc) => doc.id !== id))
      setSelectedIds((current) => current.filter((selectedId) => selectedId !== id))
      if (id === activeDocumentId) setActiveDocumentId(null)
    } catch (deleteError) {
      showError(deleteError)
    }
  }

  function openDocument(id) {
    setActiveDocumentId(id)
    setSidebarOpen(false)
  }

  async function openConversation(id) {
    setLoadingMessages(true)
    setError('')
    try {
      const savedMessages = await api.getMessages(id)
      setConversationId(id)
      setMessages(savedMessages)
      setSidebarOpen(false)
    } catch (loadError) {
      showError(loadError)
    } finally {
      setLoadingMessages(false)
    }
  }

  function startConversation() {
    setConversationId(null)
    setMessages([])
    setSidebarOpen(false)
  }

  async function deleteConversation(id) {
    if (!window.confirm(t.confirmDeleteConversation)) return
    try {
      await api.deleteConversation(id)
      setConversations((current) => current.filter((item) => item.id !== id))
      if (id === conversationId) startConversation()
    } catch (deleteError) {
      showError(deleteError)
    }
  }

  async function askQuestion(question) {
    setPendingQuestion(question)
    setError('')
    try {
      let id = conversationId
      if (!id) {
        const conversation = await api.createConversation(question.slice(0, 80))
        id = conversation.id
        setConversations((current) => [conversation, ...current])
        setConversationId(id)
      }
      await api.askQuestion(id, question, selectedIds)
      setMessages(await api.getMessages(id))
      return true
    } catch (askError) {
      showError(askError)
      return false
    } finally {
      setPendingQuestion(null)
    }
  }

  function askFromOverview(question) {
    // On smaller screens, the overview covers the chat.
    if (!window.matchMedia('(min-width: 80rem)').matches) setActiveDocumentId(null)
    askQuestion(question)
  }

  const translatedUploads = uploads.map((upload) => ({
    ...upload,
    error: t.errors[upload.error] || upload.error,
  }))

  return (
    <div className="frame-glow flex h-dvh overflow-hidden lg:gap-3 lg:p-3">
      <Sidebar
        t={t}
        isOpen={sidebarOpen}
        disabled={chatBusy}
        onClose={() => setSidebarOpen(false)}
        onNewConversation={startConversation}
      >
        <DocumentPanel
          t={t}
          documents={documents}
          uploads={translatedUploads}
          showGeminiNotice={[status?.llm_provider, status?.embedding_provider].includes(
            'gemini',
          )}
          selectedIds={selectedIds}
          activeId={activeDocumentId}
          busy={!status || documentsBusy || chatBusy}
          onSelectionChange={setSelectedIds}
          onUpload={uploadDocuments}
          onDismissUpload={removeUpload}
          onOpen={openDocument}
          onReindex={reindexDocument}
          onDelete={deleteDocument}
        />
        <ConversationList
          t={t}
          conversations={conversations}
          activeId={conversationId}
          disabled={chatBusy}
          onSelect={openConversation}
          onDelete={deleteConversation}
        />
      </Sidebar>

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden bg-page lg:rounded-3xl">
        <Header
          t={t}
          title={activeConversation?.title || t.newConversation}
          selectedCount={selectedIds.length}
          documentCount={documents.length}
          status={status}
          theme={theme}
          onThemeChange={setTheme}
          language={language}
          onLanguageChange={setLanguage}
          onOpenSidebar={() => setSidebarOpen(true)}
        />

        {error && (
          <div
            role="alert"
            className="mx-4 mt-4 flex animate-appear items-center gap-3 rounded-2xl border border-danger bg-panel px-4 py-3 text-sm font-medium text-danger shadow-card lg:mx-8"
          >
            <Icon name="info" />
            <p className="flex-1">{t.errors[error] || error}</p>
            <button onClick={() => setError('')} aria-label={t.dismiss}>
              <Icon name="close" />
            </button>
          </div>
        )}

        <Chat
          t={t}
          messages={messages}
          documents={documents}
          suggestions={suggestions}
          isOffline={status?.mode === 'offline'}
          canAsk={canAsk}
          hasSelection={selectedIds.length > 0}
          pendingQuestion={pendingQuestion}
          onAsk={askQuestion}
        />
      </div>

      {activeDocument && (
        <OverviewPanel
          t={t}
          document={activeDocument}
          documents={documents}
          language={language}
          hasLlm={hasLlm}
          isCreating={overviewId === activeDocument.id}
          busy={documentsBusy || chatBusy}
          canAsk={canAsk && selectedIds.includes(activeDocument.id)}
          onCreate={createOverviewFromPanel}
          onAsk={askFromOverview}
          onClose={() => setActiveDocumentId(null)}
        />
      )}
    </div>
  )
}
