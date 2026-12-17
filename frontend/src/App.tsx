import { useState, useEffect } from 'react'
import './App.css'

const API_URL = 'http://127.0.0.1:8000'

interface Interview {
  job_id: string
  created_at: string
  status: string
  overall_score: number | null
}

interface Report {
  job_id: string
  user_id: string
  status: string
  created_at: string
  overall_score: number | null
  dimension_scores: Record<string, number> | null
  category_scores: Record<string, number> | null
  interview: Turn[] | null
}

interface Turn {
  question: string
  answer: string
  category: string
  overall_score: number
  dimension_scores: Record<string, number>
  feedback: Record<string, string>
}

const scoreTier = (score: number) =>
  score >= 4.2 ? 'good' : score >= 3 ? 'ok' : 'weak'

function App() {
  const [userId] = useState<string>(() => {
    const stored = localStorage.getItem('userId')
    return stored || Math.random().toString(36).substring(7)
  })

  const [report, setReport] = useState<Report | null>(null)
  const [history, setHistory] = useState<Interview[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)

  // Save userId to localStorage
  useEffect(() => {
    localStorage.setItem('userId', userId)
  }, [userId])

  const uploadFile = async (file: File) => {
    setLoading(true)
    setError(null)
    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('user_id', userId)

      const res = await fetch(`${API_URL}/upload`, {
        method: 'POST',
        body: formData,
      })
      if (!res.ok) throw new Error('Failed to upload file')
      const data = await res.json()
      setReport(null)
      fetchReport(data.job_id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error uploading file')
    } finally {
      setLoading(false)
    }
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      setSelectedFile(file)
      uploadFile(file)
    }
  }

  const fetchReport = async (id: string) => {
    try {
      const res = await fetch(`${API_URL}/report/${id}`)
      if (!res.ok) throw new Error('Failed to fetch report')
      const data = await res.json()
      setReport(data)

      // Poll if still processing
      if (data.status === 'processing') {
        setTimeout(() => fetchReport(id), 2000)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error fetching report')
    }
  }

  const fetchHistory = async () => {
    try {
      const res = await fetch(`${API_URL}/history/${userId}`)
      if (!res.ok) throw new Error('Failed to fetch history')
      const data = await res.json()
      setHistory(data.interviews)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error fetching history')
    }
  }

  useEffect(() => {
    fetchHistory()
  }, [userId])

  return (
    <div className="app">
      <header className="header">
        <h1>Behavioral Interview Coach</h1>
        <div className="user-info">
          <p>User ID: <code>{userId}</code></p>
        </div>
      </header>

      <main className="main">
        {/* Upload Section */}
        <section className="section">
          <h2>Upload Interview Recording</h2>
          <div className="upload-area">
            <input
              type="file"
              accept="audio/*"
              onChange={handleFileSelect}
              disabled={loading}
              id="audio-input"
              style={{ display: 'none' }}
            />
            <label htmlFor="audio-input" className="upload-label">
              <span className="btn-primary" style={{ display: 'inline-block', cursor: loading ? 'not-allowed' : 'pointer' }}>
                {selectedFile ? `Selected: ${selectedFile.name}` : loading ? 'Processing...' : 'Choose Audio File'}
              </span>
            </label>
            <p style={{ marginTop: '1rem', fontSize: '0.9rem', color: '#666' }}>
              Supported: MP3, WAV, M4A, etc. (Max 45 minutes)
            </p>
          </div>
          {error && <div className="error">{error}</div>}
        </section>

        {/* Report Section */}
        {report && (
          <section className="section">
            <h2>Interview Report</h2>
            <div className="report">
              <p><strong>Job ID:</strong> {report.job_id}</p>
              <p><strong>Status:</strong> <span className={`status ${report.status}`}>{report.status}</span></p>

              {report.status === 'complete' && report.overall_score !== null && (
                <>
                  <div className="score-card">
                    <h3>Overall Score</h3>
                    <div className="score">{report.overall_score.toFixed(1)}/5</div>
                  </div>

                  {report.dimension_scores && (
                    <div className="dimensions">
                      <h3>Dimension Scores</h3>
                      <div className="grid">
                        {Object.entries(report.dimension_scores).map(([dim, score]) => (
                          <div key={dim} className="dimension-card">
                            <h4>{dim}</h4>
                            <div className="score">{score.toFixed(1)}</div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {report.category_scores && (
                    <div className="categories">
                      <h3>Category Scores</h3>
                      <div className="grid">
                        {Object.entries(report.category_scores).map(([cat, score]) => (
                          <div key={cat} className="category-card">
                            <h4>{cat}</h4>
                            <div className="score">{score.toFixed(1)}</div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {report.interview && report.interview.length > 0 && (
                    <div className="turns">
                      <h3>Question by Question</h3>
                      {report.interview.map((turn, i) => (
                        <div key={i} className={`turn-card ${scoreTier(turn.overall_score)}`}>
                          <div className="turn-header">
                            <span className="turn-category">Q{i + 1} · {turn.category}</span>
                            <span className="turn-badge">{turn.overall_score.toFixed(1)}/5</span>
                          </div>
                          <p className="turn-q"><strong>Q:</strong> {turn.question}</p>
                          <p className="turn-a"><strong>A:</strong> {turn.answer}</p>
                          <ul className="turn-feedback">
                            {Object.entries(turn.feedback).map(([dim, text]) => (
                              <li key={dim}>
                                <strong>{dim} ({turn.dimension_scores[dim]}):</strong> {text}
                              </li>
                            ))}
                          </ul>
                        </div>
                      ))}
                    </div>
                  )}
                </>
              )}

              {report.status === 'processing' && (
                <p className="processing">Processing your interview... Checking every 2 seconds.</p>
              )}
            </div>
          </section>
        )}

        {/* History Section */}
        {history.length > 0 && (
          <section className="section">
            <h2>Interview History</h2>
            <div className="history">
              {history.map((interview) => (
                <div key={interview.job_id} className="history-item">
                  <div>
                    <p><strong>{new Date(interview.created_at).toLocaleString()}</strong></p>
                    <p>Status: <span className={`status ${interview.status}`}>{interview.status}</span></p>
                    {interview.overall_score && <p>Score: {interview.overall_score.toFixed(1)}/5</p>}
                  </div>
                  <button
                    onClick={() => fetchReport(interview.job_id)}
                    className="btn-secondary"
                  >
                    View
                  </button>
                </div>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  )
}

export default App
