import { useState, useRef } from 'react'
import { Upload, CheckCircle, AlertCircle, Loader } from 'lucide-react'
import { ingestFile } from '../api/client'

export default function FileUplaod() {
    const [status, setStatus] = useState('idle') // idle, loading, success, error
    const [message, setMessage] = useState('')
    const fileInputRef = useRef(null)

    const handleFile = async (file) => {
        if (!file) return
        setStatus('loading')
        setMessage('Ingesting ${file.name}...')

        try {
            const result = await ingestFile(file)
            setStatus('success')
            setMessage(
                `✔️ ${result.filename} - ${result.chunks_created} chunks stored`
            )
        } catch (error) {
            setStatus('error')
            setMessage(error.response?.data?.detail || 'Ingestion failed')
        }
    }

    const handleDrop = (e) => {
        e.preventDefault()
        const file = e.dataTransfer.files[0]
        handleFile(file)
    }

    const statusColors = {
        idle: 'var(--border)',
        loading: 'var(--accent)',
        success: 'var(--success)',
        error: 'var(--error)',
    }

    const StatusIcon = {
        idle: Upload,
        loading: Loader,
        success: CheckCircle,
        error: AlertCircle,
    }[status]

    return (
        <div 
            onDrop={handleDrop}
            onDragOver={(e) => e.preventDefault()}
            onClick={() => fileInputRef.current?.click()}
            style={{
                border: '1.5px dashed ${statusColors[status]}',
                borderRadius: 'var(--radius-md)',
                padding: '20px',
                cursor: 'pointer',
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                gap: '8px',
                transition: 'all 0.2s ease',
                background: status === 'loading'
                    ? 'var(--accent-dim)'
                    : 'transparent',
            }}
        >
            <StatusIcon
                size={20}
                color={statusColors[status]}
                style={status == 'loading'
                    ? { animation: 'spin 1s linear infinite' }
                    : {}}
            />
            <p style={{
                fontSize: '12px',
                color: status === 'idle'
                    ? 'var(--text-muted'
                    : statusColors[status],
                textAlign: 'center',
            }}>
                {status === 'idle'
                    ? 'Drop a PDF, MD, or TXT file'
                    : message}
            </p>
            <input
                ref={fileInputRef}
                type="file"
                accept=".pdf, .md, .txt"
                style={{ display: 'none' }}
                onChange={(e) => handleFile(e.target.files[0])}
            />
        </div>
    )
}