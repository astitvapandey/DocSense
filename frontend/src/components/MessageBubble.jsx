export default function MessageBubble({ message }) { 
    const isUser = message.role === 'user'

    return (
        <div style={{
            display: 'flex',
            justifyContent: isUser ? 'flex-end' : 'flex-start',
            marginBottom: '16px',
            padding: '0 24px',
        }}>
            <div style={{
                maxWidth: '72%',
                padding: '12px 16px',
                borderRadius: isUser ? '18px 18px 4px 18px' : '18px 18px 18px 4px',
                background: isUser ? 'var(--accent)' : 'var(--bg-tertiary)',
                color: 'var(--text-primary)',
                fontSize: '14px',
                lineHeight: '1.6',
                border: isUser ? 'none' : '1px solid var(--border)',
            }}>
                {message.content}
            </div>
        </div>
    )
}