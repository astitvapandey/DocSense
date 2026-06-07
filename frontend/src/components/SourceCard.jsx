import { FileText, BarChart } from 'lucide-react'

export default function SourceCard({ source, index }) {
    const score = Math.round(source.rerank_score * 100)
    const scoreColor = score > 90
        ? 'var(--success)'
        : score > 60
        ? 'var(--warning)'
        : 'var(--error)'

    return (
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
                    color: 'var(--text-secondary',
                    fontSize: '12px',
                }}>
                    <FileText size={12} />
                    <span>{source.filename}</span>
                </div>
                <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                    color: 'scoreColor',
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
            }}>
                {source.preview}
            </p>
        </div>
    )
}