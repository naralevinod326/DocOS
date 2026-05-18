import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'
import { Toaster } from 'react-hot-toast'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'DocOS - AI Document Editor',
  description: 'AI-native PDF editor and converter with magic layers',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.className} bg-docos-bg text-docos-text min-h-screen overflow-hidden`}>
        {children}
        <Toaster 
          position="bottom-right"
          toastOptions={{
            style: {
              background: '#1a1a24',
              color: '#e4e4ed',
              border: '1px solid #2d2d3d',
            },
          }}
        />
      </body>
    </html>
  )
}
