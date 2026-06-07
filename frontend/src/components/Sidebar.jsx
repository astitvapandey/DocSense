import { useLocation, useNavigate } from "react-router-dom"
import { MessageSquare, BarChart2, Zap } from 'lucide-react'

const navItems = [
    { path: '/chat', icon: MessageSquare, label: 'Chat' },
    { path: '/monitoring', icon: BarChart2, label: 'Monitor' },
]

export default function Sidebar() {
    const location = useLocation()
    const navigate = useNavigate()

    return (
        <aside style={{
            width: '64px',
            height: '100vh',
            background: 'var(--bg-secondary)',
            borderRight: '1px solid var(--border)',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            padding: '20px 0',
            gap: '8px',
            position: 'fixed',
            left: 0,
            top: 0,
            zIndex: 100,
        }}>
            {/* Logo */}
            <div style={{
                width: '36px',
                height: '36px',
                background: 'var(--accent)',
                borderRadius: 'var(--radius-sm)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                marginBottom: '24px',
            }}>
                <Zap size={18} color='white' />
            </div>

            {/* Nav Items */}
            {navItems.map(({ path, icon: Icon, label }) => {
                const isActive = location.pathname === path
                return (
                    <button
                        key={path}
                        onClick={() => navigate(path)}
                        title={label}
                        style={{
                            width: '44px',
                            height: '44px',
                            borderRadius: 'var(--radius-sm)',
                            border: 'none',
                            background: isActive
                                ? 'var(--accent-dim)'
                                : 'transparent',
                            color: isActive
                                ? 'var(--accent)'
                                : 'var(--text-muted)',
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContext: 'center',
                            transition: 'all 0.15s ease',
                        }}
                    >
                        <Icon size={18} />
                    </button>
                )
            })}
        </aside>
    )
}