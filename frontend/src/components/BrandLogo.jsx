export function BrandLogo({ theme = 'light', size = 28 }) {
  const textColor = theme === 'dark' ? '#FFFFFF' : '#0F172A'
  return (
    <div style={{ display: 'inline-flex', alignItems: 'center', gap: 10 }}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <rect width="32" height="32" rx="8" fill="#2563EB" />
        <path
          d="M9.5 16.5L14 21L22.5 11.5"
          stroke="#FFFFFF"
          strokeWidth="2.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="22.5" cy="11.5" r="2.2" fill="#93C5FD" />
      </svg>
      <span
        style={{
          fontSize: '1.02rem',
          fontWeight: 800,
          letterSpacing: '-0.025em',
          color: textColor,
          lineHeight: 1,
        }}
      >
        LeadSquad <span style={{ color: '#2563EB' }}>AI</span>
      </span>
    </div>
  )
}
