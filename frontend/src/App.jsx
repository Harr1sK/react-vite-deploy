
import { useEffect, useRef, useState } from 'react'
import './App.css'
import Auth from './Auth'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

// ==========================================
// MAIN APP
// ==========================================

function App() {
  // AUTHENTICATION STATE

  const [token, setToken] = useState(
    () => sessionStorage.getItem('knowflow_token')
  )

  const [currentUser, setCurrentUser] = useState(null)
  const [authLoading, setAuthLoading] = useState(true)
  const [activePage, setActivePage] = useState('Dashboard')

  // DOCUMENT STATE

  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [search, setSearch] = useState('')
  const [department, setDepartment] = useState('All')
  const [status, setStatus] = useState('All')

  const [selectedDocument, setSelectedDocument] = useState(null)
  const [documentDetails, setDocumentDetails] = useState(null)
  const [detailLoading, setDetailLoading] = useState(false)

  // UPLOAD STATE

  const [uploadOpen, setUploadOpen] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadMessage, setUploadMessage] = useState('')
  const [uploadError, setUploadError] = useState('')

  // UPDATE CENTRE STATE

  const [pendingUpdates, setPendingUpdates] = useState([])
  const [updateLoading, setUpdateLoading] = useState(false)
  const [updateError, setUpdateError] = useState('')
  const [processingVersionId, setProcessingVersionId] = useState(null)
  const [rejectionVersionId, setRejectionVersionId] = useState(null)
  const [rejectionReason, setRejectionReason] = useState('')

  // CHAT STATE

  const [chatMessages, setChatMessages] = useState([])
  const [chatInput, setChatInput] = useState('')
  const [chatLoading, setChatLoading] = useState(false)
  const [chatError, setChatError] = useState('')

  const isAdmin = currentUser?.role === 'admin'

  // ==========================================
  // AUTHENTICATION
  // ==========================================

  useEffect(() => {
    async function validateSession() {
      if (!token) {
        setCurrentUser(null)
        setAuthLoading(false)
        return
      }

      try {
        const response = await fetch(`${API_URL}/auth/me`, {
          headers: {
            Authorization: `Bearer ${token}`
          }
        })

        if (!response.ok) {
          throw new Error('Session expired')
        }

        const result = await response.json()

        setCurrentUser(result.user)

        setActivePage(
          result.user.role === 'admin'
            ? 'Dashboard'
            : 'AI Assistant'
        )

      } catch (error) {
        sessionStorage.removeItem('knowflow_token')
        setToken(null)
        setCurrentUser(null)

      } finally {
        setAuthLoading(false)
      }
    }

    validateSession()
  }, [token])

  function handleLogin({ token, user }) {
    sessionStorage.setItem('knowflow_token', token)

    setToken(token)
    setCurrentUser(user)

    setActivePage(
      user.role === 'admin'
        ? 'Dashboard'
        : 'AI Assistant'
    )
  }

  function handleLogout() {
    sessionStorage.removeItem('knowflow_token')

    setToken(null)
    setCurrentUser(null)

    setDocuments([])
    setSelectedDocument(null)
    setDocumentDetails(null)
    setPendingUpdates([])
    setChatMessages([])
    setChatInput('')

    setError('')
    setChatError('')
    setUpdateError('')
    setUploadError('')
    setUploadMessage('')

    setActivePage('AI Assistant')
  }

  // ==========================================
  // DOCUMENT LOADING
  // ==========================================

  useEffect(() => {
    if (isAdmin && token) {
      fetchDocuments()
    } else {
      setDocuments([])
      setLoading(false)
    }
  }, [token, currentUser?.role])

  async function fetchDocuments() {
    if (!token || currentUser?.role !== 'admin') {
      return
    }

    try {
      setLoading(true)
      setError('')

      const response = await fetch(`${API_URL}/documents/`, {
        headers: {
          Authorization: `Bearer ${token}`
        }
      })

      if (!response.ok) {
        throw new Error('Unable to retrieve documents.')
      }

      const data = await response.json()

      setDocuments(data.documents || [])

    } catch (err) {
      setError(err.message || 'Could not connect to KNOWFLOW API.')

    } finally {
      setLoading(false)
    }
  }

  async function openDocument(documentId) {
    try {
      setSelectedDocument(documentId)
      setDocumentDetails(null)
      setDetailLoading(true)
      setError('')

      const response = await fetch(
        `${API_URL}/documents/${documentId}`,
        {
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      )

      if (!response.ok) {
        throw new Error('Unable to load document details.')
      }

      const data = await response.json()

      setDocumentDetails(data)

    } catch (err) {
      setError(err.message || 'Unable to load document.')

    } finally {
      setDetailLoading(false)
    }
  }

  function closeDocument() {
    setSelectedDocument(null)
    setDocumentDetails(null)
    setError('')
  }

  async function restoreDocument() {
    if (!documentDetails?.is_archived) return

    const confirmed = window.confirm(
      `Are you sure you want to restore "${documentDetails.title}"?`
    )

    if (!confirmed) return

    try {
      const response = await fetch(
        `${API_URL}/documents/${selectedDocument}/restore`,
        {
          method: 'PATCH',
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to restore document.')
      }

      alert('Document restored successfully.')

      setSelectedDocument(null)
      setDocumentDetails(null)

      await fetchDocuments()

    } catch (err) {
    alert(err.message || 'An error occurred while restoring the document.')
    }
  }

  async function archiveDocument() {
    if (!documentDetails || documentDetails.is_archived) return

    const confirmed = window.confirm(
      `Are you sure you want to archive "${documentDetails.title}"?`
    )

    if (!confirmed) return

    try {
      const response = await fetch(
        `${API_URL}/documents/${selectedDocument}/archive`,
        {
          method: 'PATCH',
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to archive document.')
      }

      alert('Document archived successfully.')

      setSelectedDocument(null)
      setDocumentDetails(null)

      await fetchDocuments()

    } catch (err) {
      alert(err.message || 'An error occurred while archiving the document.')
    }
  }

  async function permanentlyDeleteDocument() {
    if (!documentDetails?.is_archived) {
      alert('Archive this document before permanently deleting it.')
      return
    }

    const confirmed = window.confirm(
      `Are you sure you want to permanently delete "${documentDetails.title}"? This will delete all versions and cannot be undone.`
    )

    if (!confirmed) return

    try {
      const response = await fetch(
        `${API_URL}/documents/${selectedDocument}/permanent`,
        {
          method: 'DELETE',
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to delete document.')
      }

      alert('Document permanently deleted.')

      setSelectedDocument(null)
      setDocumentDetails(null)

      await fetchDocuments()

    } catch (err) {
      alert(err.message || 'An error occurred while deleting the document.')
    }
  }

  // ==========================================
  // DOCUMENT UPLOAD
  // ==========================================

  async function handleUpload(formData) {
    try {
      setUploading(true)
      setUploadError('')
      setUploadMessage('')

      const response = await fetch(`${API_URL}/documents/upload`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`
        },
        body: formData
      })

      const result = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof result.detail === 'string'
            ? result.detail
            : 'Document upload failed.'
        )
      }

      setUploadMessage(
        result.message || 'Document uploaded successfully.'
      )

      setUploadOpen(false)
      setActivePage('Knowledge Hub')

      setSearch('')
      setDepartment('All')
      setStatus('All')

      await fetchDocuments()

    } catch (err) {
      setUploadError(
        err.message || 'Something went wrong during upload.'
      )

    } finally {
      setUploading(false)
    }
  }

  // ==========================================
  // UPDATE CENTRE
  // ==========================================

  async function fetchPendingUpdates() {
    if (!token || currentUser?.role !== 'admin') {
      return
    }

    try {
      setUpdateLoading(true)
      setUpdateError('')

      const response = await fetch(`${API_URL}/documents/`, {
        headers: {
          Authorization: `Bearer ${token}`
        }
      })

      if (!response.ok) {
        throw new Error('Unable to retrieve documents.')
      }

      const data = await response.json()

      const docs = (data.documents || []).filter(
        doc => !doc.is_archived
      )

      const versionResults = await Promise.all(
        docs.map(async doc => {
          const versionResponse = await fetch(
            `${API_URL}/documents/${doc.document_id}/versions`,
            {
              headers: {
                Authorization: `Bearer ${token}`
              }
            }
          )

          if (!versionResponse.ok) {
            return []
          }

          const versionData = await versionResponse.json()

          return (versionData.versions || [])
            .filter(version => version.status === 'pending_approval')
            .map(version => ({
              ...version,
              document_id: doc.document_id,
              title: doc.title,
              department: doc.department
            }))
        })
      )

      setPendingUpdates(versionResults.flat())

    } catch (err) {
      setUpdateError(
        err.message || 'Could not load pending updates.'
      )

    } finally {
      setUpdateLoading(false)
    }
  }

  async function approveUpdate(versionId) {
    try {
      setProcessingVersionId(versionId)
      setUpdateError('')

      const response = await fetch(
        `${API_URL}/documents/versions/${versionId}/approve`,
        {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      )

      const result = await response.json()

      if (!response.ok) {
        throw new Error(result.detail || 'Approval failed.')
      }

      await fetchPendingUpdates()
      await fetchDocuments()

    } catch (err) {
      setUpdateError(err.message || 'Approval failed.')

    } finally {
      setProcessingVersionId(null)
    }
  }

  async function rejectUpdate(versionId) {
    if (!rejectionReason.trim()) {
      setUpdateError('Please provide a rejection reason.')
      return
    }

    try {
      setProcessingVersionId(versionId)
      setUpdateError('')

      const response = await fetch(
        `${API_URL}/documents/versions/${versionId}/reject`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`
          },
          body: JSON.stringify({
            rejection_reason: rejectionReason
          })
        }
      )

      const result = await response.json()

      if (!response.ok) {
        throw new Error(result.detail || 'Rejection failed.')
      }

      setRejectionVersionId(null)
      setRejectionReason('')

      await fetchPendingUpdates()
      await fetchDocuments()

    } catch (err) {
      setUpdateError(err.message || 'Rejection failed.')

    } finally {
      setProcessingVersionId(null)
    }
  }

  // ==========================================
  // AI ASSISTANT
  // ==========================================

  async function sendChatMessage(event, suggestedQuestion = null) {
    event?.preventDefault()

    const question = (suggestedQuestion ?? chatInput).trim()

    if (!question || chatLoading) return

    setChatError('')
    setChatInput('')

    setChatMessages(previous => [
      ...previous,
      {
        role: 'user',
        content: question
      }
    ])

    setChatLoading(true)

    try {
      const response = await fetch(`${API_URL}/chat/ask`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          question
        })
      })

      const result = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof result.detail === 'string'
            ? result.detail
            : 'Failed to generate an answer.'
        )
      }

      setChatMessages(previous => [
        ...previous,
        {
          role: 'assistant',
          content: result.answer || 'No answer was returned.',
          sources: result.sources || []
        }
      ])

    } catch (err) {
      setChatError(
        err.message || 'Unable to connect to the AI assistant.'
      )

    } finally {
      setChatLoading(false)
    }
  }

  function clearChat() {
    if (chatLoading) return

    setChatMessages([])
    setChatInput('')
    setChatError('')
  }

  // ==========================================
  // DASHBOARD DATA
  // ==========================================

  const totalDocuments = documents.length

  const archivedDocuments = documents.filter(
    doc => doc.is_archived
  ).length

  const activeDocuments = totalDocuments - archivedDocuments

  const approvedDocuments = documents.filter(
    doc =>
      doc.latest_version_status === 'approved' &&
      !doc.is_archived
  ).length

  const departments = [
    'All',
    ...new Set(
      documents.map(doc => doc.department).filter(Boolean)
    )
  ]

  const filteredDocuments = documents.filter(doc => {
    const matchesSearch = (doc.title || '')
      .toLowerCase()
      .includes(search.toLowerCase())

    const matchesDepartment =
      department === 'All' || doc.department === department

    let matchesStatus = true

    if (status === 'Archived') {
      matchesStatus = doc.is_archived
    } else if (status === 'Active') {
      matchesStatus = !doc.is_archived
    } else if (status !== 'All') {
      matchesStatus =
        doc.latest_version_status === status
    }

    return (
      matchesSearch &&
      matchesDepartment &&
      matchesStatus
    )
  })

  // ==========================================
  // NAVIGATION
  // ==========================================

  const navigation = isAdmin
    ? [
        { name: 'Dashboard', icon: '⌂' },
        { name: 'Knowledge Hub', icon: '▤' },
        { name: 'Update Centre', icon: '⟳' },
        { name: 'AI Assistant', icon: '✧' }
      ]
    : [
        { name: 'AI Assistant', icon: '✧' }
      ]

  function navigateTo(page) {
    setActivePage(page)
    closeDocument()

    if (page === 'Update Centre') {
      fetchPendingUpdates()
    }
  }

  // ==========================================
  // AUTHENTICATION SCREEN
  // ==========================================

  if (authLoading) {
    return (
      <div className="auth-loading">
        Loading KNOWFLOW...
      </div>
    )
  }

  if (!currentUser) {
    return <Auth onLogin={handleLogin} />
  }

  // ==========================================
  // MAIN LAYOUT
  // ==========================================

  return (
    <div className="app-container">

      <aside className="sidebar">

        <div className="brand">
          <div className="brand-icon">✿</div>

          <div>
            <h2>KNOWFLOW</h2>
            <span>AI KNOWLEDGE SYSTEM</span>
          </div>
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">WORKSPACE</p>

          {navigation.map(item => (
            <button
              key={item.name}
              className={`nav-item ${
                activePage === item.name ? 'active' : ''
              }`}
              onClick={() => navigateTo(item.name)}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.name}

              {item.name === 'Update Centre' &&
                pendingUpdates.length > 0 && (
                  <span className="nav-count">
                    {pendingUpdates.length}
                  </span>
                )}
            </button>
          ))}
        </div>

        <div className="sidebar-bottom">
          <div className="leaf-decoration">✿</div>
          <p>Knowledge grows when it is shared.</p>
          <span>KNOWFLOW v1.0</span>
        </div>

      </aside>

      <main className="main-content">

        <header className="topbar">
          <div>
            <p className="breadcrumb">
              WORKSPACE / {activePage.toUpperCase()}
            </p>

            <h2>
              {selectedDocument
                ? 'Document Details'
                : activePage}
            </h2>
          </div>

          <div className="topbar-right">
            <div className="status-indicator">
              <span className="status-dot"></span>
              System Online
            </div>

            <div
              className="profile-avatar"
              title={currentUser.full_name}
            >
              {currentUser.full_name?.charAt(0).toUpperCase() || 'U'}
            </div>

            <button
              className="text-button"
              onClick={handleLogout}
            >
              Log out
            </button>
          </div>
        </header>

        <section className="page-content">

          {isAdmin && error && (
            <div className="error-message">
              <strong>Error:</strong> {error}

              <button onClick={fetchDocuments}>
                Try again
              </button>
            </div>
          )}

          {isAdmin && activePage === 'Dashboard' && (
            <Dashboard
              documents={documents}
              loading={loading}
              totalDocuments={totalDocuments}
              activeDocuments={activeDocuments}
              approvedDocuments={approvedDocuments}
              archivedDocuments={archivedDocuments}
              fetchDocuments={fetchDocuments}
              openKnowledgeHub={() => navigateTo('Knowledge Hub')}
              openDocument={openDocument}
            />
          )}

          {isAdmin && activePage === 'Knowledge Hub' && (
            <KnowledgeHub
              documents={filteredDocuments}
              loading={loading}
              token={token}
              search={search}
              setSearch={setSearch}
              department={department}
              setDepartment={setDepartment}
              departments={departments}
              status={status}
              setStatus={setStatus}
              fetchDocuments={fetchDocuments}
              openDocument={openDocument}
              selectedDocument={selectedDocument}
              documentDetails={documentDetails}
              detailLoading={detailLoading}
              closeDocument={closeDocument}
              permanentlyDeleteDocument={permanentlyDeleteDocument}
              archiveDocument={archiveDocument}
              restoreDocument={restoreDocument}
              openUpload={() => {
                setUploadError('')
                setUploadMessage('')
                setUploadOpen(true)
              }}
              uploadMessage={uploadMessage}
            />
          )}

          {isAdmin && activePage === 'Update Centre' && (
            <UpdateCentre
              updates={pendingUpdates}
              loading={updateLoading}
              error={updateError}
              processingVersionId={processingVersionId}
              rejectionVersionId={rejectionVersionId}
              rejectionReason={rejectionReason}
              setRejectionVersionId={setRejectionVersionId}
              setRejectionReason={setRejectionReason}
              approveUpdate={approveUpdate}
              rejectUpdate={rejectUpdate}
              refresh={fetchPendingUpdates}
            />
          )}

          {activePage === 'AI Assistant' && (
            <ChatAssistant
              messages={chatMessages}
              input={chatInput}
              setInput={setChatInput}
              loading={chatLoading}
              error={chatError}
              sendMessage={sendChatMessage}
              clearChat={clearChat}
            />
          )}

        </section>
      </main>

      {isAdmin && uploadOpen && (
        <UploadModal
          onClose={() => setUploadOpen(false)}
          onUpload={handleUpload}
          uploading={uploading}
          error={uploadError}
        />
      )}

    </div>
  )
}

// ==========================================
// DASHBOARD
// ==========================================

function Dashboard({
  documents,
  loading,
  totalDocuments,
  activeDocuments,
  approvedDocuments,
  archivedDocuments,
  fetchDocuments,
  openKnowledgeHub,
  openDocument
}) {
  return (
    <>
      <div className="welcome-section">
        <div>
          <p className="eyebrow">KNOWLEDGE OVERVIEW</p>
          <h1>Good to see you again.</h1>

          <p className="welcome-description">
            Here's what's happening with your organisation's knowledge.
          </p>
        </div>

        <button
          className="refresh-button"
          onClick={fetchDocuments}
        >
          ↻ Refresh data
        </button>
      </div>

      <div className="stats-grid">

        <StatCard
          title="Total Documents"
          value={loading ? '...' : totalDocuments}
          description="All uploaded documents"
          icon="▤"
          color="blue"
        />

        <StatCard
          title="Active Documents"
          value={loading ? '...' : activeDocuments}
          description="Currently available documents"
          icon="◈"
          color="light-blue"
        />

        <StatCard
          title="Approved Documents"
          value={loading ? '...' : approvedDocuments}
          description="Latest version approved"
          icon="✓"
          color="green"
        />

        <StatCard
          title="Archived Documents"
          value={loading ? '...' : archivedDocuments}
          description="Stored in archive"
          icon="▣"
          color="purple"
        />

      </div>

      <div className="content-grid">

        <section className="panel documents-panel">
          <div className="panel-header">
            <div>
              <h3>Recent Documents</h3>
              <p>Your organisation's latest knowledge files</p>
            </div>

            <button
              className="text-button"
              onClick={openKnowledgeHub}
            >
              View all →
            </button>
          </div>

          {loading ? (
            <p className="empty-message">
              Loading documents...
            </p>
          ) : documents.length === 0 ? (
            <p className="empty-message">
              No documents uploaded yet.
            </p>
          ) : (
            <div className="document-list">
              {documents.slice(0, 5).map(doc => (
                <div
                  className="document-row clickable-row"
                  key={doc.document_id}
                  onClick={() => openDocument(doc.document_id)}
                >
                  <div className="document-icon">PDF</div>

                  <div className="document-info">
                    <strong>{doc.title}</strong>
                    <span>
                      {doc.department || 'General'} Department
                    </span>
                  </div>

                  <div className="document-status">
                    <span className={getStatusClass(doc)}>
                      {getStatusLabel(doc)}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="panel activity-panel">
          <div className="panel-header">
            <div>
              <h3>Knowledge Health</h3>
              <p>Document status overview</p>
            </div>
          </div>

          <div className="health-illustration">✿</div>

          <h4>Your knowledge base is growing.</h4>

          <p className="health-description">
            KNOWFLOW keeps your company's information organised,
            searchable and up to date.
          </p>

          <div className="health-footer">
            <span>Active knowledge</span>
            <strong>
              {loading ? '...' : activeDocuments} documents
            </strong>
          </div>
        </section>

      </div>
    </>
  )
}


// ==========================================
// KNOWLEDGE HUB
// ==========================================

function KnowledgeHub({
  documents,
  loading,
  token,
  search,
  setSearch,
  department,
  setDepartment,
  departments,
  status,
  setStatus,
  fetchDocuments,
  openDocument,
  selectedDocument,
  documentDetails,
  detailLoading,
  closeDocument,
  permanentlyDeleteDocument,
  archiveDocument,
  restoreDocument,
  openUpload,
  uploadMessage
}) {

  return (
    <div className="knowledge-hub">

      <div className="welcome-section">
        <div>
          <p className="eyebrow">COMPANY KNOWLEDGE</p>
          <h1>Knowledge Hub</h1>
          <p className="welcome-description">
            Browse, search and manage your company's documents.
          </p>
        </div>

        <button
          className="upload-button"
          onClick={openUpload}
        >
          + Upload Document
        </button>
      </div>

      {uploadMessage && (
        <div className="success-message">
          {uploadMessage}
          <p>
            The document is awaiting administrator approval.
          </p>
        </div>
      )}

      <section className="panel">

        <div className="panel-header">
          <div>
            <h3>All Documents</h3>
            <p>Search and filter your document library.</p>
          </div>

          <button
            className="text-button"
            onClick={fetchDocuments}
          >
            ↻ Refresh
          </button>
        </div>

        <div className="filter-bar">

          <input
            type="text"
            placeholder="Search documents..."
            value={search}
            onChange={e => setSearch(e.target.value)}
          />

          <select
            value={department}
            onChange={e => setDepartment(e.target.value)}
          >
            {departments.map(item => (
              <option key={item} value={item}>
                {item === 'All' ? 'All departments' : item}
              </option>
            ))}
          </select>

          <select
            value={status}
            onChange={e => setStatus(e.target.value)}
          >
            <option value="All">All statuses</option>
            <option value="Active">Active</option>
            <option value="Archived">Archived</option>
            <option value="approved">Approved</option>
            <option value="pending_approval">Pending approval</option>
            <option value="rejected">Rejected</option>
            <option value="superseded">Superseded</option>
          </select>

        </div>

        {loading ? (
          <p className="empty-message">
            Loading documents...
          </p>
        ) : documents.length === 0 ? (
          <p className="empty-message">
            No documents match your search.
          </p>
        ) : (
          <div className="table-container">
            <table className="documents-table">

              <thead>
                <tr>
                  <th>Document</th>
                  <th>Department</th>
                  <th>Latest Version</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {documents.map(doc => (
                  <tr key={doc.document_id}>

                    <td>
                      <div className="table-document">
                        <div className="document-icon">PDF</div>
                        <strong>{doc.title}</strong>
                      </div>
                    </td>

                    <td>{doc.department}</td>

                    <td>
                      {doc.latest_version
                        ? `Version ${doc.latest_version}`
                        : 'No versions'}
                    </td>

                    <td>
                      <span className={getStatusClass(doc)}>
                        {getStatusLabel(doc)}
                      </span>
                    </td>

                    <td>
                      <button
                        className="text-button"
                        onClick={() => openDocument(doc.document_id)}
                      >
                        View details →
                      </button>
                    </td>

                  </tr>
                ))}
              </tbody>

            </table>
          </div>
        )}

      </section>

      {/* DOCUMENT DETAILS MODAL */}

      {selectedDocument && (
        <div
          className="document-modal-overlay"
          onClick={closeDocument}
        >

          <div
            className="document-modal-content"
            onClick={e => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-label="Document details"
          >

            <button
              className="document-modal-close"
              onClick={closeDocument}
              aria-label="Close document details"
            >
              ×
            </button>

            <DocumentDetails
              document={documentDetails}
              loading={detailLoading}
              token={token}
              closeDocument={closeDocument}
              permanentlyDeleteDocument={permanentlyDeleteDocument}
              archiveDocument={archiveDocument}
              restoreDocument={restoreDocument}
            />

          </div>

        </div>
      )}

    </div>
  )
}


function DocumentDetails({
  document,
  loading,
  token,
  closeDocument,
  permanentlyDeleteDocument,
  archiveDocument,
  restoreDocument
}) {
  const [selectedVersionId, setSelectedVersionId] = useState('')
  const [previewUrl, setPreviewUrl] = useState('')
  const [previewLoading, setPreviewLoading] = useState(false)
  const [previewError, setPreviewError] = useState('')

  const versions = document?.versions || []

  const selectedVersion =
    versions.find(
      version => String(version.version_id) === String(selectedVersionId)
    ) || versions[0]

  const activeVersionId = selectedVersion?.version_id

  // Load the selected PDF securely using the authentication token.
  useEffect(() => {
    if (!document || !activeVersionId || !token) {
      setPreviewUrl('')
      setPreviewLoading(false)
      return
    }

    const controller = new AbortController()
    let objectUrl = ''

    async function loadPreview() {
      try {
        setPreviewLoading(true)
        setPreviewError('')
        setPreviewUrl('')

        const response = await fetch(
          `${API_URL}/documents/${document.document_id}/versions/${activeVersionId}/preview`,
          {
            headers: {
              Authorization: `Bearer ${token}`
            },
            signal: controller.signal
          }
        )

        if (!response.ok) {
          throw new Error('Unable to load this PDF version.')
        }

        const blob = await response.blob()
        objectUrl = URL.createObjectURL(blob)

        setPreviewUrl(objectUrl)
      } catch (error) {
        if (error.name !== 'AbortError') {
          setPreviewError(error.message || 'PDF preview failed.')
        }
      } finally {
        if (!controller.signal.aborted) {
          setPreviewLoading(false)
        }
      }
    }

    loadPreview()

    return () => {
      controller.abort()

      if (objectUrl) {
        URL.revokeObjectURL(objectUrl)
      }
    }
  }, [document?.document_id, activeVersionId, token])

  // Loading state
  if (loading) {
    return (
      <section className="panel document-details">
        <p className="empty-message">
          Loading document details...
        </p>
      </section>
    )
  }

  // Missing document state
  if (!document) {
    return (
      <section className="panel document-details">
        <p className="empty-message">
          Document details could not be loaded.
        </p>

        <button
          className="text-button back-button"
          onClick={closeDocument}
        >
          ← Back to Knowledge Hub
        </button>
      </section>
    )
  }

  const isArchived = document.is_archived

  return (
    <section className="panel document-details">

      {/* BACK NAVIGATION */}
      <button
        className="text-button back-button"
        onClick={closeDocument}
      >
        ← Back to Knowledge Hub
      </button>

      {/* DOCUMENT HEADER */}
      <div className="detail-heading redesigned-detail-heading">

        <div className="detail-title-area">
          <div className="detail-icon-large">
            <span>PDF</span>
          </div>

          <div className="detail-title-content">
            <p className="eyebrow">
              KNOWLEDGE HUB / DOCUMENT
            </p>

            <h1>{document.title}</h1>

            <div className="detail-subtitle">
              <span>{document.department} Department</span>
              <span className="detail-separator">•</span>
              <span>{document.total_versions} versions</span>
            </div>
          </div>
        </div>
      </div>

      {/* DOCUMENT ACTIONS */}
      <div className="detail-actions">

        <div className={`document-status-badge ${isArchived ? 'archived' : 'active'}`}>
          <span className="status-indicator"></span>
          {isArchived ? 'Archived' : 'Active'}
        </div>

        {!isArchived && (
          <button
            className="archive-document-button"
            onClick={archiveDocument}
          >
            Archive Document
          </button>
        )}

        {isArchived && (
          <>
            <button
              className="restore-document-button"
              onClick={restoreDocument}
            >
              Restore Document
            </button>

            <button
              className="delete-document-button"
              onClick={permanentlyDeleteDocument}
            >
              Delete Permanently
            </button>
          </>
        )}

      </div>

      {/* DOCUMENT INFORMATION */}
      <div className="detail-information">

        <div>
          <span>Description</span>
          <strong>
            {document.description || 'No description provided.'}
          </strong>
        </div>

        <div>
          <span>Total versions</span>
          <strong>{document.total_versions}</strong>
        </div>

        <div>
          <span>Created</span>
          <strong>{formatDate(document.created_at)}</strong>
        </div>

        <div>
          <span>Document status</span>
          <strong>
            {isArchived ? 'Archived' : 'Active'}
          </strong>
        </div>

      </div>

      {/* PDF PREVIEW */}
      <div className="pdf-preview-section">

        <div className="pdf-preview-header">
          <div>
            <h3>Document Preview</h3>
            <p>
              View the contents of an uploaded PDF version.
            </p>
          </div>

          {versions.length > 0 && (
            <div className="pdf-version-selector">
              <label htmlFor="pdf-version-select">
                Select version
              </label>

              <select
                id="pdf-version-select"
                value={activeVersionId || ''}
                onChange={e => setSelectedVersionId(e.target.value)}
              >
                {versions.map(version => (
                  <option
                    key={version.version_id}
                    value={version.version_id}
                  >
                    Version {version.version_number}
                    {' — '}
                    {version.status.replaceAll('_', ' ')}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>

        {previewLoading && (
          <div className="pdf-preview-message">
            <div className="pdf-loading-spinner"></div>
            <p>Loading PDF preview...</p>
          </div>
        )}

        {previewError && (
          <div className="pdf-preview-error">
            <p>{previewError}</p>
          </div>
        )}

        {!previewLoading && !previewError && previewUrl && (
          <div className="pdf-viewer-container">
            <iframe
              key={previewUrl}
              src={previewUrl}
              title={`Preview of ${document.title}`}
              className="pdf-viewer"
            />
          </div>
        )}

        {!versions.length && (
          <p className="empty-message">
            No PDF versions are available to preview.
          </p>
        )}

      </div>

      {/* VERSION HISTORY */}
      <div className="version-history">

        <div className="panel-header">
          <div>
            <h3>Version History</h3>
            <p>
              Track every uploaded version of this document.
            </p>
          </div>

          <span className="version-count">
            {versions.length} versions
          </span>
        </div>

        {versions.length > 0 ? (
          <div className="version-list">

            {versions.map(version => (
              <div
                className="version-row"
                key={version.version_id}
              >

                <div className="version-icon">
                  <span>V{version.version_number}</span>
                </div>

                <div className="version-info">
                  <strong>
                    Version {version.version_number}
                  </strong>

                  <span>
                    {version.original_filename}
                  </span>

                  <span>
                    Uploaded: {formatDate(version.uploaded_at)}
                  </span>

                  {version.approved_by && (
                    <span>
                      Approved by: {version.approved_by}
                    </span>
                  )}
                </div>

                <span className={`status-pill ${version.status}`}>
                  {version.status.replaceAll('_', ' ')}
                </span>

              </div>
            ))}

          </div>
        ) : (
          <p className="empty-message">
            No version history available.
          </p>
        )}

      </div>

    </section>
  )
}

// ==========================================
// UPDATE CENTRE
// ==========================================

function UpdateCentre({
  updates,
  loading,
  error,
  processingVersionId,
  rejectionVersionId,
  rejectionReason,
  setRejectionVersionId,
  setRejectionReason,
  approveUpdate,
  rejectUpdate,
  refresh
}) {
  return (
    <div className="update-centre">

      <div className="update-heading">
        <div>
          <p className="eyebrow">DOCUMENT GOVERNANCE</p>
          <h1>Review Updates</h1>
          <p>
            Review proposed changes before they become part
            of your organisation's AI knowledge base.
          </p>
        </div>

        <button
          className="refresh-button"
          onClick={refresh}
        >
          ↻ Refresh
        </button>
      </div>

      <div className="update-summary panel">
        <div>
          <span>Pending approvals</span>
          <h2>{loading ? '...' : updates.length}</h2>
        </div>

        <span className="status-pill pending">
          Awaiting review
        </span>
      </div>

      {error && (
        <div className="error-message">
          {error}
        </div>
      )}

      {loading ? (
        <div className="panel">
          <p className="empty-message">
            Loading pending updates...
          </p>
        </div>
      ) : updates.length === 0 ? (
        <div className="panel update-empty">
          <div className="health-illustration">✓</div>
          <h3>You're all caught up.</h3>
          <p>
            There are currently no pending document updates.
          </p>
        </div>
      ) : (
        <div className="update-list">

          {updates.map(update => {
            let report = update.change_report

            if (typeof report === 'string') {
              try {
                report = JSON.parse(report)
              } catch {
                report = null
              }
            }

            const summary = report?.summary || {}

            return (
              <section
                className="panel update-card"
                key={update.version_id}
              >

                <div className="update-card-header">
                  <div>
                    <p className="eyebrow">
                      {update.department || 'General'} Department
                    </p>

                    <h3>{update.title}</h3>

                    <p className="update-version">
                      Version {update.version_number}
                      {' · '}
                      Uploaded {formatDate(update.uploaded_at)}
                    </p>
                  </div>

                  <span className="status-pill pending">
                    Pending approval
                  </span>
                </div>

                <div className="change-summary-grid">

                  <div>
                    <strong>{summary.total_changes ?? 0}</strong>
                    <span>Total changes</span>
                  </div>

                  <div>
                    <strong>{summary.added ?? 0}</strong>
                    <span>Added</span>
                  </div>

                  <div>
                    <strong>{summary.modified ?? 0}</strong>
                    <span>Modified</span>
                  </div>

                  <div>
                    <strong>{summary.removed ?? 0}</strong>
                    <span>Removed</span>
                  </div>

                </div>

                <div className="change-details">
                  <h4>Detected changes</h4>

                  {report?.changes?.length > 0 ? (
                    report.changes.map((change, index) => (
                      <div
                        className="change-item"
                        key={index}
                      >
                        {Object.entries(change).map(([key, value]) => (
                          <p key={key}>
                            <strong>
                              {key.replaceAll('_', ' ')}:
                            </strong>
                            {' '}
                            {typeof value === 'object' && value !== null
                              ? JSON.stringify(value)
                              : String(value ?? '')}
                          </p>
                        ))}
                      </div>
                    ))
                  ) : (
                    <p className="empty-message">
                      No individual changes were reported.
                    </p>
                  )}
                </div>

                {rejectionVersionId === update.version_id ? (
                  <div className="rejection-form">
                    <label>Reason for rejection</label>

                    <textarea
                      rows={3}
                      placeholder="Explain why this update is being rejected..."
                      value={rejectionReason}
                      onChange={e => setRejectionReason(e.target.value)}
                    />

                    <div className="update-actions">
                      <button
                        className="cancel-button"
                        onClick={() => {
                          setRejectionVersionId(null)
                          setRejectionReason('')
                        }}
                        disabled={processingVersionId === update.version_id}
                      >
                        Cancel
                      </button>

                      <button
                        className="reject-button"
                        onClick={() => rejectUpdate(update.version_id)}
                        disabled={processingVersionId === update.version_id}
                      >
                        {processingVersionId === update.version_id
                          ? 'Rejecting...'
                          : 'Confirm rejection'}
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="update-actions">
                    <button
                      className="reject-button"
                      onClick={() => {
                        setRejectionVersionId(update.version_id)
                        setRejectionReason('')
                      }}
                      disabled={processingVersionId !== null}
                    >
                      Reject
                    </button>

                    <button
                      className="approve-button"
                      onClick={() => approveUpdate(update.version_id)}
                      disabled={processingVersionId !== null}
                    >
                      {processingVersionId === update.version_id
                        ? 'Approving...'
                        : 'Approve update'}
                    </button>
                  </div>
                )}

              </section>
            )
          })}

        </div>
      )}

    </div>
  )
}

// ==========================================
// AI ASSISTANT
// ==========================================

function ChatAssistant({
  messages,
  input,
  setInput,
  loading,
  error,
  sendMessage,
  clearChat
}) {
  const messagesEndRef = useRef(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: 'smooth'
    })
  }, [messages, loading])

  const suggestedQuestions = [
    'How should employees contact IT?',
    'What are the IT department working hours?',
    'What does the company IT manual say about support?'
  ]

  return (
    <div className="chat-page">

      <div className="chat-heading">

        <div>
          <p className="eyebrow">KNOWFLOW INTELLIGENCE</p>
          <h1>AI Knowledge Assistant</h1>
          <p>
            Ask questions and get answers from your approved company documents.
          </p>
        </div>

        <div className="chat-heading-actions">
          <div className="chat-status">
            <span className="status-dot"></span>
            AI Ready
          </div>

          {messages.length > 0 && (
            <button
              className="text-button"
              onClick={clearChat}
              disabled={loading}
            >
              Clear conversation
            </button>
          )}
        </div>

      </div>

      <div className="chat-window">

        <div className="chat-messages">

          {messages.length === 0 && (
            <div className="chat-welcome">

              <div className="chat-welcome-icon">✧</div>

              <h2>How can I help you today?</h2>

              <p>
                I can search your approved company manuals and
                provide answers with document references.
              </p>

              <div className="suggested-questions">
                <span>TRY ASKING</span>

                {suggestedQuestions.map((question, index) => (
                  <button
                    key={index}
                    type="button"
                    onClick={() => sendMessage(null, question)}
                    disabled={loading}
                  >
                    {question}
                    <span>→</span>
                  </button>
                ))}

              </div>

            </div>
          )}

          {messages.map((message, index) => (
            <div
              className={`chat-message ${message.role}`}
              key={index}
            >

              <div className="message-avatar">
                {message.role === 'user' ? 'U' : '✧'}
              </div>

              <div className="message-content">

                <span className="message-role">
                  {message.role === 'user'
                    ? 'You'
                    : 'KNOWFLOW AI'}
                </span>

                <p className="message-text">
                  {message.content}
                </p>

                {message.sources?.length > 0 && (
                  <div className="message-sources">

                    <strong>Sources</strong>

                    {message.sources.map((source, sourceIndex) => (
                      <div
                        className="source-item"
                        key={sourceIndex}
                      >

                        <span className="source-icon">
                          PDF
                        </span>

                        <div>
                          <strong>
                            {source.document || 'Company document'}
                          </strong>

                          <span>
                            Version {source.version ?? 'N/A'}
                            {' · '}
                            Page {source.page ?? 'N/A'}
                          </span>
                        </div>

                      </div>
                    ))}

                  </div>
                )}

              </div>

            </div>
          ))}

          {loading && (
            <div className="chat-message assistant">

              <div className="message-avatar">✧</div>

              <div className="message-content">
                <span className="message-role">
                  KNOWFLOW AI
                </span>

                <p className="typing-indicator">
                  Searching company knowledge...
                </p>
              </div>

            </div>
          )}

          <div ref={messagesEndRef} />

        </div>

        {error && (
          <div className="chat-error">
            <strong>Unable to generate answer:</strong> {error}
          </div>
        )}

        <form
          className="chat-input-area"
          onSubmit={sendMessage}
        >

          <textarea
            placeholder="Ask KNOWFLOW anything about your company..."
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault()
                sendMessage(e)
              }
            }}
            rows={2}
            disabled={loading}
          />

          <button
            type="submit"
            disabled={loading || !input.trim()}
          >
            {loading ? 'Thinking...' : 'Send ↑'}
          </button>

        </form>

        <p className="chat-disclaimer">
          KNOWFLOW AI answers using information from approved documents.
        </p>

      </div>

    </div>
  )
}

// ==========================================
// UPLOAD MODAL
// ==========================================

function UploadModal({
  onClose,
  onUpload,
  uploading,
  error
}) {
  const [title, setTitle] = useState('')
  const [department, setDepartment] = useState('')
  const [description, setDescription] = useState('')
  const [file, setFile] = useState(null)

  function submitUpload(e) {
    e.preventDefault()

    if (!file) return

    const formData = new FormData()

    formData.append('title', title)
    formData.append('department', department)
    formData.append('description', description)
    formData.append('file', file)

    onUpload(formData)
  }

  return (
    <div className="modal-overlay">
      <div className="upload-modal">

        <div className="modal-header">
          <div>
            <p className="eyebrow">KNOWLEDGE MANAGEMENT</p>
            <h2>Upload New Document</h2>
            <p>Add a new company manual to KNOWFLOW.</p>
          </div>

          <button
            type="button"
            className="modal-close"
            onClick={onClose}
            disabled={uploading}
          >
            ×
          </button>
        </div>

        <form onSubmit={submitUpload}>

          <label>Document Title *</label>

          <input
            type="text"
            placeholder="e.g. Employee IT Manual"
            value={title}
            onChange={e => setTitle(e.target.value)}
            required
          />

          <label>Department *</label>

          <input
            type="text"
            placeholder="e.g. IT, HR, Finance"
            value={department}
            onChange={e => setDepartment(e.target.value)}
            required
          />

          <label>Description</label>

          <textarea
            placeholder="Briefly describe this document..."
            value={description}
            onChange={e => setDescription(e.target.value)}
            rows={3}
          />

          <label>PDF Document *</label>

          <input
            type="file"
            accept=".pdf,application/pdf"
            onChange={e => setFile(e.target.files?.[0] || null)}
            required
          />

          {file && (
            <p className="selected-file">
              Selected: {file.name}
            </p>
          )}

          {error && (
            <div className="upload-error">
              {error}
            </div>
          )}

          <div className="upload-note">
            New documents are submitted for administrator approval
            before becoming available to the AI assistant.
          </div>

          <div className="modal-actions">

            <button
              type="button"
              className="cancel-button"
              onClick={onClose}
              disabled={uploading}
            >
              Cancel
            </button>

            <button
              type="submit"
              className="upload-button"
              disabled={uploading || !file}
            >
              {uploading ? 'Uploading...' : 'Upload Document'}
            </button>

          </div>

        </form>
      </div>
    </div>
  )
}

// ==========================================
// REUSABLE COMPONENTS
// ==========================================

function StatCard({
  title,
  value,
  description,
  icon,
  color
}) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${color}`}>
        {icon}
      </div>

      <p className="stat-title">{title}</p>
      <h2>{value}</h2>

      <span className="stat-description">
        {description}
      </span>
    </div>
  )
}

// ==========================================
// HELPERS
// ==========================================

function getStatusLabel(doc) {
  if (doc.is_archived) return 'Archived'
  return doc.latest_version_status || 'Unknown'
}

function getStatusClass(doc) {
  if (doc.is_archived) return 'status-pill archived'

  if (doc.latest_version_status === 'approved') {
    return 'status-pill approved'
  }

  if (doc.latest_version_status === 'pending_approval') {
    return 'status-pill pending'
  }

  if (doc.latest_version_status === 'rejected') {
    return 'status-pill rejected'
  }

  if (doc.latest_version_status === 'superseded') {
    return 'status-pill superseded'
  }

  return 'status-pill'
}

function formatDate(date) {
  if (!date) return 'Not available'

  return new Date(date).toLocaleString()
}

export default App
