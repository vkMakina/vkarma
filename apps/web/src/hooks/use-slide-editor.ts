'use client'

import { useState, useEffect, useCallback, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import { toast } from 'react-hot-toast'
import { tracking } from '@/lib/observability'
import type { Slide } from '@vkarma/slide-ast'

interface SlideEditorState {
  slides: Slide[]
  currentSlideIndex: number
  history: Array<{ slides: Slide[]; currentSlideIndex: number }>
  historyIndex: number
  isLoading: boolean
  error: string | null
}

export function useSlideEditor(presentationId: string, initialSlides: Slide[] = []) {
  const queryClient = useQueryClient()
  const [state, setState] = useState<SlideEditorState>({
    slides: initialSlides,
    currentSlideIndex: 0,
    history: [{ slides: initialSlides, currentSlideIndex: 0 }],
    historyIndex: 0,
    isLoading: false,
    error: null
  })

  const maxHistorySize = 50
  const saveTimeoutRef = useRef<NodeJS.Timeout>()

  // Load presentation data
  const { data: presentationData, isLoading, error } = useQuery(
    ['presentation', presentationId],
    async () => {
      const response = await fetch(`/api/presentations/${presentationId}`)
      if (!response.ok) {
        throw new Error('Failed to load presentation')
      }
      return response.json()
    },
    {
      enabled: !!presentationId,
      onSuccess: (data) => {
        if (data.slides && data.slides.length > 0) {
          setState(prev => ({
            ...prev,
            slides: data.slides,
            history: [{ slides: data.slides, currentSlideIndex: 0 }],
            historyIndex: 0
          }))
        }
      },
      onError: (error: any) => {
        setState(prev => ({ ...prev, error: error.message }))
      }
    }
  )

  // Auto-save mutation
  const saveMutation = useMutation(
    async (slides: Slide[]) => {
      const response = await fetch(`/api/presentations/${presentationId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ slides })
      })
      if (!response.ok) {
        throw new Error('Failed to save presentation')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['presentation', presentationId])
      },
      onError: (error: any) => {
        toast.error(`Save failed: ${error.message}`)
        tracking.trackError(error, { presentation_id: presentationId })
      }
    }
  )

  // Add to history for undo/redo
  const addToHistory = useCallback((slides: Slide[], currentSlideIndex: number) => {
    setState(prev => {
      const newHistory = prev.history.slice(0, prev.historyIndex + 1)
      newHistory.push({ slides: [...slides], currentSlideIndex })
      
      // Limit history size
      if (newHistory.length > maxHistorySize) {
        newHistory.shift()
      }
      
      return {
        ...prev,
        history: newHistory,
        historyIndex: newHistory.length - 1
      }
    })
  }, [])

  // Auto-save with debouncing
  const autoSave = useCallback((slides: Slide[]) => {
    if (saveTimeoutRef.current) {
      clearTimeout(saveTimeoutRef.current)
    }
    
    saveTimeoutRef.current = setTimeout(() => {
      saveMutation.mutate(slides)
    }, 2000) // 2 second delay
  }, [saveMutation])

  // Slide operations
  const addSlide = useCallback((templateId?: string) => {
    const newSlide: Slide = {
      id: `slide_${Date.now()}`,
      title: `Slide ${state.slides.length + 1}`,
      elements: [],
      layout: 'blank',
      templateId,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString()
    }

    const newSlides = [...state.slides, newSlide]
    const newIndex = newSlides.length - 1

    setState(prev => ({
      ...prev,
      slides: newSlides,
      currentSlideIndex: newIndex
    }))

    addToHistory(newSlides, newIndex)
    autoSave(newSlides)

    tracking.trackUserAction('slide_added', {
      presentation_id: presentationId,
      slide_count: newSlides.length,
      template_id: templateId
    })
  }, [state.slides, presentationId, addToHistory, autoSave])

  const deleteSlide = useCallback((index: number) => {
    if (state.slides.length <= 1) {
      toast.error('Cannot delete the last slide')
      return
    }

    const newSlides = state.slides.filter((_, i) => i !== index)
    const newIndex = Math.min(state.currentSlideIndex, newSlides.length - 1)

    setState(prev => ({
      ...prev,
      slides: newSlides,
      currentSlideIndex: newIndex
    }))

    addToHistory(newSlides, newIndex)
    autoSave(newSlides)

    tracking.trackUserAction('slide_deleted', {
      presentation_id: presentationId,
      slide_count: newSlides.length
    })
  }, [state.slides, state.currentSlideIndex, presentationId, addToHistory, autoSave])

  const duplicateSlide = useCallback((index: number) => {
    const slideToClone = state.slides[index]
    if (!slideToClone) return

    const newSlide: Slide = {
      ...slideToClone,
      id: `slide_${Date.now()}`,
      title: `${slideToClone.title} (Copy)`,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString()
    }

    const newSlides = [
      ...state.slides.slice(0, index + 1),
      newSlide,
      ...state.slides.slice(index + 1)
    ]
    const newIndex = index + 1

    setState(prev => ({
      ...prev,
      slides: newSlides,
      currentSlideIndex: newIndex
    }))

    addToHistory(newSlides, newIndex)
    autoSave(newSlides)

    tracking.trackUserAction('slide_duplicated', {
      presentation_id: presentationId,
      slide_count: newSlides.length
    })
  }, [state.slides, presentationId, addToHistory, autoSave])

  const selectSlide = useCallback((index: number) => {
    if (index >= 0 && index < state.slides.length) {
      setState(prev => ({
        ...prev,
        currentSlideIndex: index
      }))

      tracking.trackUserAction('slide_selected', {
        presentation_id: presentationId,
        slide_index: index
      })
    }
  }, [state.slides.length, presentationId])

  const updateSlide = useCallback((index: number, slideData: any) => {
    const newSlides = [...state.slides]
    if (newSlides[index]) {
      newSlides[index] = {
        ...newSlides[index],
        ...slideData,
        updatedAt: new Date().toISOString()
      }

      setState(prev => ({
        ...prev,
        slides: newSlides
      }))

      // Add to history less frequently for content updates
      if (Math.random() < 0.1) { // 10% chance to add to history
        addToHistory(newSlides, state.currentSlideIndex)
      }
      
      autoSave(newSlides)
    }
  }, [state.slides, state.currentSlideIndex, addToHistory, autoSave])

  // Undo/Redo operations
  const undo = useCallback(() => {
    if (state.historyIndex > 0) {
      const newIndex = state.historyIndex - 1
      const historyState = state.history[newIndex]
      
      setState(prev => ({
        ...prev,
        slides: historyState.slides,
        currentSlideIndex: historyState.currentSlideIndex,
        historyIndex: newIndex
      }))

      autoSave(historyState.slides)

      tracking.trackUserAction('slide_undo', {
        presentation_id: presentationId
      })
    }
  }, [state.historyIndex, state.history, presentationId, autoSave])

  const redo = useCallback(() => {
    if (state.historyIndex < state.history.length - 1) {
      const newIndex = state.historyIndex + 1
      const historyState = state.history[newIndex]
      
      setState(prev => ({
        ...prev,
        slides: historyState.slides,
        currentSlideIndex: historyState.currentSlideIndex,
        historyIndex: newIndex
      }))

      autoSave(historyState.slides)

      tracking.trackUserAction('slide_redo', {
        presentation_id: presentationId
      })
    }
  }, [state.historyIndex, state.history, presentationId, autoSave])

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey) {
        switch (e.key) {
          case 'z':
            e.preventDefault()
            if (e.shiftKey) {
              redo()
            } else {
              undo()
            }
            break
          case 'y':
            e.preventDefault()
            redo()
            break
          case 's':
            e.preventDefault()
            saveMutation.mutate(state.slides)
            break
        }
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [undo, redo, saveMutation, state.slides])

  // Cleanup
  useEffect(() => {
    return () => {
      if (saveTimeoutRef.current) {
        clearTimeout(saveTimeoutRef.current)
      }
    }
  }, [])

  return {
    slides: state.slides,
    currentSlideIndex: state.currentSlideIndex,
    addSlide,
    deleteSlide,
    duplicateSlide,
    selectSlide,
    updateSlide,
    undo,
    redo,
    canUndo: state.historyIndex > 0,
    canRedo: state.historyIndex < state.history.length - 1,
    isLoading: isLoading || state.isLoading,
    error: error?.message || state.error,
    isSaving: saveMutation.isLoading
  }
}