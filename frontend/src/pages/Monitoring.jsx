import { useState, useEffect } from 'react'
import { Database, Cpu, FileText, RefreshCw } from 'lucide-react'
import Sidebar from '../components/Sidebar'
import { getStats } from '../api/client'

function StatCard({ icon: Icon, label, value, color = 'var(--accent)' }) {
    return (
        <div style={{
            background: 'var(--bg-secondary)',
            border: '1px solid var(--border)',
            borderRadius: 'var(--radius-md)',
            padding: '20px',
            display: 'flex',
            alignItems: 'center',
            gap: '16px',
        }}>
            <div style={{
                width: '44px',
                height: '44px',
                borderRadius: 'var(--radius-sm)',
                background: `${color}20`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
            }}>
                <Icon size={20} color={color} />
            </div>
            <div>
                <p style={{
                    fontSize: '11px',
                    color: 'var(--text-muted)',
                    textTransform: 'uppercase',
                    letterSpacing: '0.08em',
                    marginBottom: '4px',
                }}>{label}</p>
                <p style={{
                    fontSize: '20px',
                    fontWeight: 700,
                    color: 'var(--text-primary)',
                }}>{value}</p>
            </div>
        </div>
    )
}

export default function Monitoring() {
    const [stats, setStats] = useState(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState(null)

    const fetchStats = async () => {
        setLoading(true)
        setError(null)
        try {
            const data = await getStats()
            setStats(data)
        } catch (e) {
            setError('Failed to fetch stats. Is the backend running?')
        } finally {
            setLoading(false)
        }
    }

    useEffect(() => {
        fetchStats()
    }, [])

    return (
        <div style={{
            display: 'flex',
            height: '100vh',
            background: 'var(--bg-primary)',
        }}>
            <Sidebar />

            <div style={{
                marginLeft: '64px',
                flex: 1,
                padding: '32px',
                overflowY: 'auto',
            }}>
                {/* Header */}
                <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    marginBottom: '32px',
                }}>
                    <div>
                        <h1 style={{
                            fontSize: '20px',
                            fontWeight: 700,
                            color: 'var(--text-primary)',
                        }}>System Monitor</h1>
                        <p style={{
                            fontSize: '13px',
                            color: 'var(--text-muted)',
                            marginTop: '4px',
                        }}>Vector store and model statistics</p>
                    </div>
                    <button
                        onClick={fetchStats}
                        style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: '6px',
                            padding: '8px 14px',
                            background: 'var(--bg-secondary)',
                            border: '1px solid var(--border)',
                            borderRadius: 'var(--radius-sm)',
                            color: 'var(--text-secondary)',
                            cursor: 'pointer',
                            fontSize: '13px',
                        }}
                    >
                        <RefreshCw size={13} />
                        Refresh
                    </button>
                </div>

                {loading && (
                    <p style={{ color: 'var(--text-muted)' }}>Loading...</p>
                )}

                {error && (
                    <p style={{ color: 'var(--error)' }}>{error}</p>
                )}

                {stats && (
                    <div style={{
                        display: 'grid',
                        gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))',
                        gap: '16px',
                    }}>
                        <StatCard
                            icon={Database}
                            label="Total Chunks"
                            value={stats.total_chunks}
                            color="var(--accent)"
                        />
                        <StatCard
                            icon={FileText}
                            label="Collection"
                            value={stats.collection_name}
                            color="var(--success)"
                        />
                        <StatCard
                            icon={Cpu}
                            label="Embedding Model"
                            value={stats.embedding_model}
                            color="var(--warning)"
                        />
                    </div>
                )}
            </div>
        </div>
    )
}