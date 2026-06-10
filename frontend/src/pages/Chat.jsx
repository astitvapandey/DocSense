import { useState, useRef, useEffect } from 'react'
import { Send, Loader } from 'lucide-react'
import Sidebar from '../components/Sidebar'
import MessageBubble from '../components/MessageBubble'
import SourceCard from '../components/SourceCard'
import FileUpload from '../components/FileUpload'
import { queryDocuments } from '../api/client'

export default function Chat() {
    const [messages, setMessages] = useState([
        {
            id: 1,
            role: 'assistant',
            content: 'Hello, I\'m DocSense. Upload a document and ask me anything about it.',
        }
    ])
    const [sources, setSources] = useState([])
    const [input, setInput] = useState('')
    const [loading, setLoading] = useState(false)
    const bottomRef = useRef(null)
    const [provider, setProvider] = useState('mistral')

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, [messages])

    const handleSubmit = async (e) => {
        e.preventDefault()
        if(!input.trim() || loading) return

        const question = input.trim()
        setInput('')
        setLoading(true)
        setSources([])

        // Add user message immediately
        setMessages(prev => [...prev, {
            id: Date.now(),
            role: 'user',
            content: question,
        }])

        try {
            const result = await queryDocuments(question, null, null, provider)

            setMessages(prev => [...prev, {
                id: Date.now() + 1,
                role: 'assistant',
                content: result.answer,
            }])

            setSources(result.sources || [])
        } catch (error) {
            const detail = error.response?.data?.detail || ''
            const message = detail.includes('429') || detail.includes('quota')
                ? `Rate limit hit for ${provider}. Try switching to a local model or wait a few minutes.`
                : 'Sorry, something went wrong. Make sure the backend is running.'
            setMessages(prev => [...prev, {
                id: Date.now() + 1,
                role: 'assistant',
                content: message,
            }])
        } finally {
            setLoading(false)
        }
    }

    return (
        <div style={{
            display: 'flex',
            height: '100vh',
            background: 'var(--bg-primary)',
        }}>
            <Sidebar />

            {/* Main chat area */}
            <div style={{
                marginLeft: '64px',
                flex: 1,
                display: 'flex',
                overflow: 'hidden',
            }}>
                {/* Message column */}
                <div style={{
                    flex: 1,
                    display: 'flex',
                    flexDirection: 'column',
                    overflow: 'hidden',
                }}>
                    {/* Header */}
                    <div style={{
                        padding: '20px 24px',
                        borderBottom: '1px solid var(--border)',
                        background: 'var(--bg-secondary)',
                    }}>
                        <h1 style={{
                            fontSize: '16px',
                            fontWeight: 600,
                            color: 'var(--text-primary)',
                        }}>DocSense</h1>
                        <p style={{
                            fontSize: '12px',
                            color: 'var(--text-muted)',
                            marginTop: '2px',
                        }}>RAG-powered technical documentation assistant</p>
                    </div>

                    {/* Messages */}
                    <div style={{
                        flex: 1,
                        overflowY: 'auto',
                        padding: '24px 0',
                    }}>
                        {messages.map(msg => (
                            <MessageBubble key={msg.id} message={msg} />
                        ))}

                        {loading && (
                            <div style={{
                                display: 'flex',
                                justifyContent: 'flex-start',
                                padding: '0 24px',
                                marginBottom: '16px',
                            }}>
                                <div style={{
                                    padding: '12px 16px',
                                    background: 'var(--bg-tertiary)',
                                    borderRadius: '18px 18px 18px 4px',
                                    border: '1px solid var(--border)',
                                    display: 'flex', 
                                    alignItems: 'center',
                                    gap: '8px',
                                    color: 'var(--text-muted)',
                                    fontSize: '13px',
                                }}>
                                    <Loader size={14}
                                        style={{
                                            animation: 'spin 1s linear infinite'
                                        }}
                                    />
                                    Thinking...
                                </div>
                            </div>                                        
                        )}
                        <div ref={bottomRef} />
                    </div>

                    {/* Input */}
                    <div style={{
                        padding: '16px 24px',
                        borderTop: '1px solid var(--border)',
                        background: 'var(--bg-secondary)',
                    }}>
                        <div style={{
                            display: 'flex',
                            gap: '8px',
                            marginBottom: '10px',
                        }}>
                            {['mistral', 'gemini-2.5-flash', 'gemini-3.5-flash'].map(p => (
                                <button
                                    key={p}
                                    onClick={() => setProvider(p)}
                                    style={{
                                        padding: '4px 10px',
                                        borderRadius: 'var(--radius-sm)',
                                        border: '1px solid',
                                        borderColor: provider === p
                                            ? 'var(--accent)'
                                            : 'var(--border)',
                                        background: provider === p
                                            ? 'var(--accent-dim)'
                                            : 'transparent',
                                        color: provider === p
                                            ? 'var(--accent)'
                                            : 'var(--text-muted',
                                        cursor: 'pointer',
                                        fontSize: '11px',
                                        fontWeight: provider === p
                                            ? 600
                                            : 400,
                                        transition: 'all 0.15s ease',
                                    }}
                                >
                                    {p}
                                </button>
                            ))}
                        </div>
                        <form
                            onSubmit={handleSubmit}
                            style={{
                                display: 'flex',
                                gap: '10px',
                                alignItems: 'center',
                            }}
                        >
                            <input
                                value={input}
                                onChange={(e) => setInput(e.target.value)}
                                placeholder="Ask anything about your documents..."
                                disabled={loading}
                                style={{
                                    flex: 1,
                                    padding: '10px 16px',
                                    background: 'var(--bg-tertiary)',
                                    border: '1px solid var(--border)',
                                    borderRadius: 'var(--radius-lg)',
                                    color: 'var(--text-primary)',
                                    fontSize: '14px',
                                    outline: 'none',
                                }}
                            />
                            <button
                                type="submit"
                                disabled={loading || !input.trim()}
                                style={{
                                    width: '38px',
                                    height: '38px',
                                    borderRadius: '50%',
                                    background: loading || !input.trim()
                                        ? 'var(--bg-tertiary)'
                                        : 'var(--accent)',
                                    border: 'none',
                                    cursor: loading || !input.trim()
                                        ? 'not-allowed'
                                        : 'pointer',
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    transition: 'background 0.2s ease',
                                }}
                            >
                                <Send size={15} color='white' />
                            </button>
                        </form>
                    </div>
                </div>

                {/* Right pandel - sources + upload */}
                <div style={{
                    width: '300px',
                    borderLeft: '1px solid var(--border)',
                    background: 'var(--bg-secondary)',
                    display: 'flex',
                    flexDirection: 'column',
                    overflow: 'hidden',
                }}>
                    {/* Upload section */}
                    <div style={{
                        padding: '20px',
                        borderBottom: '1px solid var(--border)',
                    }}>
                        <p style={{
                            fontSize: '11px',
                            fontWeight: 600,
                            color: 'var(--text-muted)',
                            textTransform: 'uppercase',
                            letterSpacing: '0.08em',
                            marginBottom: '12px',
                        }}>Documents</p>
                        <FileUpload />
                    </div>

                    {/* Sources section */}
                    <div style={{
                        flex: 1,
                        padding: '20px',
                        overflowY: 'auto',
                    }}>
                        <p style={{
                            fontSize: '11px',
                            fontWeight: 600,
                            color: 'var(--text-muted)',
                            textTransform: 'uppercase',
                            letterSpacing: '0.08em',
                            marginBottom: '12px',
                        }}>Sources</p>

                        {sources.length === 0 ? (
                            <p style={{
                                fontSize: '12px',
                                color: 'var(--text-muted)',
                            }}>
                                Sources will appear here after your first query.
                            </p>
                        ) : (
                            <div style={{
                                display: 'flex',
                                flexDirection: 'column',
                                gap: '8px',
                            }}>
                                {sources.map((src, i) => (
                                    <SourceCard
                                        key={i}
                                        source={src}
                                        index={i}
                                    />
                                ))}
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    )
}