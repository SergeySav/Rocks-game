import './globals.css'
import { AuthProvider } from '@/contexts/AuthContext'
import { LangProvider } from '@/contexts/LangContext'

export const metadata = {
  title: 'Forecast Insight - Prediction Markets Aggregator',
  description: 'Analytics, markets and news from Polymarket, Kalshi, Opinion.trade, Manifold & Futuur. Real-time prediction market data and analysis.',
  keywords: 'prediction markets, polymarket, kalshi, opinion.trade, manifold, futuur, forecasting, betting markets',
  openGraph: {
    title: 'Forecast Insight',
    description: 'Prediction markets aggregator. Analytics, markets and news.',
    type: 'website',
  },
}

export default function RootLayout({ children }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet" />
      </head>
      <body className="min-h-screen bg-gradient-to-b from-muted/30 to-background font-mono">
        <AuthProvider>
          <LangProvider>
            {children}
          </LangProvider>
        </AuthProvider>
      </body>
    </html>
  )
}
