import { useState } from 'react'
import { FileText, BarChart, X } from 'lucide-react'

export default function SourceCard({ source, index }) {
    const score = Math.round(source.rerank_score * 100)
    const scoreColor = score > 90
        ? 'var(--success)'
        : score > 60
        ? 'var(--warning)'
        : 'var(--error)'
    const [showModal, setShowModal] = useState(false)
    const words = source.preview.trim().split(/\s+/).length
    const isLong = words > 40
 
    return (
        <>
            <div style={{
                background: 'var(--bg-tertiary)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius-md)',
                padding: '12px 14px',
                display: 'flex',
                flexDirection: 'column',
                gap: '8px',
            }}>
                {/* Header */}
                <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                }}>
                    <div style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        color: 'var(--text-secondary)',
                        fontSize: '12px',
                    }}>
                        <FileText size={12} />
                        <span>{source.filename}</span>
                    </div>
                    <div style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '4px',
                        color: scoreColor,
                        fontSize: '11px',
                        fontWeight: 600,
                    }}>
                        <BarChart size={11} />
                        <span>{score}%</span>
                    </div>
                </div>

                {/* Preview */}
                <p style={{
                    fontSize: '12px',
                    color: 'var(--text-muted)',
                    lineHeight: '1.5',
                    display: '-webkit-box',
                    WebkitLineClamp: 3,
                    WebkitBoxOrient: 'vertical',
                    overflow: 'hidden',
                    margin: 0,
                }}>
                        {source.preview}
                </p>                
                {isLong && (
                    <div
                        onClick={() => setShowModal(true)}
                        style={{
                            fontSize: '10px',
                            color: 'var(--accent)',
                            cursor: 'pointer',
                            textAlign: 'right',
                            opacity: 0.8,
                        }}
                    >
                        view full chunk →
                    </div>
                )}
            </div>

            {showModal && (
                <div
                    onClick={() => setShowModal(false)}
                    style={{
                        position: 'fixed',
                        inset: 0,
                        background: 'rgba(0,0,0,6)',
                        zIndex: 1000,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        padding: '24px',
                    }}
                >
                    <div
                        onClick={e => e.stopPropagation()}
                        style={{
                            background: 'var(--bg-secondary)',
                            border: '1px solid var(--border)',
                            borderRadius: 'var(--radius-md)',
                            padding: '24px',
                            maxWidth: '600px',
                            width: '100%',
                            maxHeight: '70vh',
                            overflowY: 'auto',
                            display: 'flex',
                            flexDirection: 'column',
                            gap: '16px',
                        }}
                    >
                        <div style={{
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between',
                        }}>
                            <div style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '8px',
                                fontSize: '13px',
                                color: 'var(--text-secondary)',
                            }}>
                                <FileText size={14} />
                                <span>{source.filename}</span>
                                <span style={{ color: scoreColor, fontWeight: 600 }}>
                                    {score}%
                                </span>
                            </div>
                            <X
                                size={16}
                                onClick={() => setShowModal(false)}
                                style={{ cursor: 'pointer', color: 'var(--text-muted)' }}
                            />
                        </div>
                        <p style={{
                            fontSize: '13px',
                            color: 'var(--text-primary)',
                            lineHeight: '1.7',
                            margin: 0,
                            whiteSpace: 'pre-wrap',
                        }}>
                            {source.preview}
                        </p>
                    </div>
                </div>
            )}
        </>
    )
}