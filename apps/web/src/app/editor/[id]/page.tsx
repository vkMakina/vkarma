'use client'

import React from 'react'
import { useParams, useRouter } from 'next/navigation'
import { SlideEditor } from '@/components/editor'
import { useSession } from 'next-auth/react'
import { tracking } from '@/lib/observability'

export default function PresentationEditorPage() {
  const { data: session, status } = useSession()
  const params = useParams()
  const router = useRouter()
  const presentationId = params.id as string

  React.useEffect(() => {
    if (status === 'unauthenticated') {
      router.push('/auth/signin')
    }
  }, [status, router])

  React.useEffect(() => {
    if (presentationId) {
      tracking.trackPageView('presentation_editor', session?.user?.id)
    }
  }, [presentationId, session])

  if (status === 'loading') {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-600"></div>
      </div>
    )
  }

  if (!session) {
    return null
  }

  const handleSave = async (slides: any[]) => {
    try {
      const response = await fetch(`/api/presentations/${presentationId}`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ slides }),
      })

      if (!response.ok) {
        throw new Error('Failed to save presentation')
      }

      tracking.trackUserAction('presentation_saved', {
        presentation_id: presentationId,
        slide_count: slides.length
      })
    } catch (error) {
      console.error('Save failed:', error)
      tracking.trackError(error as Error, {
        presentation_id: presentationId
      })
    }
  }

  const handleExport = async (format: 'pptx' | 'pdf') => {
    try {
      const response = await fetch(`/api/presentations/${presentationId}/export`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ format }),
      })

      if (!response.ok) {
        throw new Error('Export failed')
      }

      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `presentation.${format}`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      window.URL.revokeObjectURL(url)

      tracking.trackUserAction('presentation_exported', {
        presentation_id: presentationId,
        format
      })
    } catch (error) {
      console.error('Export failed:', error)
      tracking.trackError(error as Error, {
        presentation_id: presentationId,
        export_format: format
      })
    }
  }

  return (
    <div className="h-screen overflow-hidden">
      <SlideEditor
        presentationId={presentationId}
        onSave={handleSave}
        onExport={handleExport}
      />
    </div>
  )
}