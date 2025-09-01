'use client'

import React, { useEffect, useRef, useState, useCallback } from 'react'
import { fabric } from 'fabric'
import { FabricCanvas } from './fabric-canvas'
import { EditorToolbar } from './editor-toolbar'
import { SlideThumbnails } from './slide-thumbnails'
import { PropertiesPanel } from './properties-panel'
import { useSlideEditor } from '@/hooks/use-slide-editor'
import { useCollaboration } from '@/hooks/use-collaboration'
import { tracking } from '@/lib/observability'
import type { Slide, SlideAST } from '@vkarma/slide-ast'

interface SlideEditorProps {
  presentationId: string
  initialSlides?: Slide[]
  onSave?: (slides: Slide[]) => void
  onExport?: (format: 'pptx' | 'pdf') => void
  readOnly?: boolean
}

export function SlideEditor({
  presentationId,
  initialSlides = [],
  onSave,
  onExport,
  readOnly = false
}: SlideEditorProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [canvas, setCanvas] = useState<fabric.Canvas | null>(null)
  const [selectedObject, setSelectedObject] = useState<fabric.Object | null>(null)
  
  const {
    slides,
    currentSlideIndex,
    addSlide,
    deleteSlide,
    duplicateSlide,
    selectSlide,
    updateSlide,
    undo,
    redo,
    canUndo,
    canRedo,
    isLoading,
    error
  } = useSlideEditor(presentationId, initialSlides)

  const {
    isConnected,
    collaborators,
    cursors
  } = useCollaboration(presentationId, readOnly)

  // Initialize Fabric.js canvas
  useEffect(() => {
    if (!canvasRef.current) return

    const fabricCanvas = new fabric.Canvas(canvasRef.current, {
      width: 1920,
      height: 1080,
      backgroundColor: '#ffffff',
      selection: !readOnly,
      interactive: !readOnly,
      defaultCursor: readOnly ? 'default' : 'default',
      hoverCursor: readOnly ? 'default' : 'move',
      moveCursor: readOnly ? 'default' : 'move'
    })

    // Configure canvas settings
    fabricCanvas.set({
      preserveObjectStacking: true,
      enableRetinaScaling: true,
      imageSmoothingEnabled: true
    })

    // Event handlers
    fabricCanvas.on('selection:created', handleSelection)
    fabricCanvas.on('selection:updated', handleSelection)
    fabricCanvas.on('selection:cleared', () => setSelectedObject(null))
    fabricCanvas.on('object:modified', handleObjectModified)
    fabricCanvas.on('path:created', handlePathCreated)

    setCanvas(fabricCanvas)

    // Track editor initialization
    tracking.trackUserAction('slide_editor_initialized', {
      presentation_id: presentationId,
      read_only: readOnly
    })

    return () => {
      fabricCanvas.dispose()
    }
  }, [presentationId, readOnly])

  // Load current slide content
  useEffect(() => {
    if (!canvas || !slides[currentSlideIndex]) return

    loadSlideContent(slides[currentSlideIndex])
  }, [canvas, slides, currentSlideIndex])

  const handleSelection = useCallback((e: fabric.IEvent) => {
    const activeObject = e.target || e.selected?.[0]
    setSelectedObject(activeObject || null)
  }, [])

  const handleObjectModified = useCallback((e: fabric.IEvent) => {
    if (!e.target || !canvas) return
    
    // Update slide with modified object
    const slideData = serializeCanvas()
    updateSlide(currentSlideIndex, slideData)
    
    tracking.trackUserAction('slide_object_modified', {
      object_type: e.target.type,
      presentation_id: presentationId
    })
  }, [canvas, currentSlideIndex, updateSlide, presentationId])

  const handlePathCreated = useCallback((e: fabric.IEvent) => {
    if (!e.path || !canvas) return
    
    // Handle drawing/annotation paths
    const slideData = serializeCanvas()
    updateSlide(currentSlideIndex, slideData)
    
    tracking.trackUserAction('slide_drawing_created', {
      presentation_id: presentationId
    })
  }, [canvas, currentSlideIndex, updateSlide, presentationId])

  const loadSlideContent = useCallback(async (slide: Slide) => {
    if (!canvas) return

    try {
      canvas.clear()
      
      if (slide.content?.fabric) {
        // Load from Fabric.js JSON
        await new Promise<void>((resolve, reject) => {
          canvas.loadFromJSON(slide.content.fabric, () => {
            canvas.renderAll()
            resolve()
          }, (error: any) => reject(error))
        })
      } else if (slide.elements) {
        // Load from slide AST elements
        await loadElementsToCanvas(slide.elements)
      }
      
      canvas.renderAll()
    } catch (error) {
      console.error('Failed to load slide content:', error)
      tracking.trackError(error as Error, {
        slide_id: slide.id,
        presentation_id: presentationId
      })
    }
  }, [canvas, presentationId])

  const loadElementsToCanvas = useCallback(async (elements: any[]) => {
    if (!canvas) return

    for (const element of elements) {
      let fabricObject: fabric.Object | null = null

      switch (element.type) {
        case 'text':
          fabricObject = new fabric.Textbox(element.content || '', {
            left: element.position?.x || 0,
            top: element.position?.y || 0,
            width: element.size?.width || 200,
            fontSize: element.style?.fontSize || 16,
            fill: element.style?.color || '#000000',
            fontFamily: element.style?.fontFamily || 'Arial',
            textAlign: element.style?.textAlign || 'left'
          })
          break

        case 'image':
          if (element.src) {
            fabricObject = await new Promise<fabric.Image>((resolve) => {
              fabric.Image.fromURL(element.src, (img) => {
                img.set({
                  left: element.position?.x || 0,
                  top: element.position?.y || 0,
                  scaleX: (element.size?.width || 200) / (img.width || 1),
                  scaleY: (element.size?.height || 200) / (img.height || 1)
                })
                resolve(img)
              })
            })
          }
          break

        case 'shape':
          if (element.shape === 'rectangle') {
            fabricObject = new fabric.Rect({
              left: element.position?.x || 0,
              top: element.position?.y || 0,
              width: element.size?.width || 100,
              height: element.size?.height || 100,
              fill: element.style?.backgroundColor || '#ffffff',
              stroke: element.style?.borderColor || '#000000',
              strokeWidth: element.style?.borderWidth || 1
            })
          } else if (element.shape === 'circle') {
            fabricObject = new fabric.Circle({
              left: element.position?.x || 0,
              top: element.position?.y || 0,
              radius: (element.size?.width || 100) / 2,
              fill: element.style?.backgroundColor || '#ffffff',
              stroke: element.style?.borderColor || '#000000',
              strokeWidth: element.style?.borderWidth || 1
            })
          }
          break
      }

      if (fabricObject) {
        canvas.add(fabricObject)
      }
    }
  }, [canvas])

  const serializeCanvas = useCallback(() => {
    if (!canvas) return null
    
    return {
      fabric: canvas.toJSON(['selectable', 'evented']),
      thumbnail: canvas.toDataURL({
        format: 'png',
        quality: 0.8,
        multiplier: 0.2
      })
    }
  }, [canvas])

  const addTextBox = useCallback(() => {
    if (!canvas) return

    const textbox = new fabric.Textbox('Click to edit text', {
      left: 100,
      top: 100,
      width: 200,
      fontSize: 16,
      fill: '#000000',
      fontFamily: 'Arial'
    })

    canvas.add(textbox)
    canvas.setActiveObject(textbox)
    canvas.renderAll()

    tracking.trackUserAction('slide_textbox_added', {
      presentation_id: presentationId
    })
  }, [canvas, presentationId])

  const addImage = useCallback(async (file: File) => {
    if (!canvas) return

    try {
      const url = URL.createObjectURL(file)
      
      const img = await new Promise<fabric.Image>((resolve) => {
        fabric.Image.fromURL(url, (fabricImg) => {
          // Scale image to fit canvas
          const maxWidth = 400
          const maxHeight = 300
          const scale = Math.min(maxWidth / fabricImg.width!, maxHeight / fabricImg.height!)
          
          fabricImg.set({
            left: 100,
            top: 100,
            scaleX: scale,
            scaleY: scale
          })
          
          resolve(fabricImg)
        })
      })

      canvas.add(img)
      canvas.setActiveObject(img)
      canvas.renderAll()
      
      URL.revokeObjectURL(url)

      tracking.trackUserAction('slide_image_added', {
        presentation_id: presentationId,
        image_type: file.type
      })
    } catch (error) {
      console.error('Failed to add image:', error)
      tracking.trackError(error as Error, {
        presentation_id: presentationId
      })
    }
  }, [canvas, presentationId])

  const addShape = useCallback((shapeType: 'rectangle' | 'circle') => {
    if (!canvas) return

    let shape: fabric.Object

    if (shapeType === 'rectangle') {
      shape = new fabric.Rect({
        left: 100,
        top: 100,
        width: 150,
        height: 100,
        fill: '#e3f2fd',
        stroke: '#1976d2',
        strokeWidth: 2
      })
    } else {
      shape = new fabric.Circle({
        left: 100,
        top: 100,
        radius: 50,
        fill: '#e8f5e8',
        stroke: '#4caf50',
        strokeWidth: 2
      })
    }

    canvas.add(shape)
    canvas.setActiveObject(shape)
    canvas.renderAll()

    tracking.trackUserAction('slide_shape_added', {
      shape_type: shapeType,
      presentation_id: presentationId
    })
  }, [canvas, presentationId])

  const deleteSelected = useCallback(() => {
    if (!canvas || !selectedObject) return

    canvas.remove(selectedObject)
    canvas.renderAll()
    setSelectedObject(null)

    tracking.trackUserAction('slide_object_deleted', {
      object_type: selectedObject.type,
      presentation_id: presentationId
    })
  }, [canvas, selectedObject, presentationId])

  const handleSave = useCallback(() => {
    if (!onSave) return
    
    const slideData = serializeCanvas()
    if (slideData) {
      const updatedSlides = [...slides]
      updatedSlides[currentSlideIndex] = {
        ...updatedSlides[currentSlideIndex],
        content: slideData
      }
      onSave(updatedSlides)
      
      tracking.trackUserAction('presentation_saved', {
        presentation_id: presentationId,
        slide_count: slides.length
      })
    }
  }, [onSave, slides, currentSlideIndex, serializeCanvas, presentationId])

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-600"></div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <div className="text-red-600 text-lg mb-2">Failed to load editor</div>
          <div className="text-gray-600">{error}</div>
        </div>
      </div>
    )
  }

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Slide Thumbnails */}
      <div className="w-64 bg-white border-r border-gray-200">
        <SlideThumbnails
          slides={slides}
          currentSlideIndex={currentSlideIndex}
          onSlideSelect={selectSlide}
          onSlideAdd={addSlide}
          onSlideDelete={deleteSlide}
          onSlideDuplicate={duplicateSlide}
          readOnly={readOnly}
        />
      </div>

      {/* Main Editor */}
      <div className="flex-1 flex flex-col">
        {/* Toolbar */}
        <EditorToolbar
          onAddText={addTextBox}
          onAddImage={addImage}
          onAddShape={addShape}
          onDelete={deleteSelected}
          onUndo={undo}
          onRedo={redo}
          onSave={handleSave}
          onExport={onExport}
          canUndo={canUndo}
          canRedo={canRedo}
          hasSelection={!!selectedObject}
          readOnly={readOnly}
          isConnected={isConnected}
          collaborators={collaborators}
        />

        {/* Canvas Container */}
        <div className="flex-1 flex justify-center items-center bg-gray-100 p-8">
          <div className="bg-white shadow-lg rounded-lg overflow-hidden">
            <FabricCanvas
              ref={canvasRef}
              width={1920}
              height={1080}
              className="max-w-full max-h-full"
              style={{ 
                maxWidth: 'calc(100vw - 32rem)',
                maxHeight: 'calc(100vh - 12rem)'
              }}
            />
          </div>
        </div>
      </div>

      {/* Properties Panel */}
      <div className="w-80 bg-white border-l border-gray-200">
        <PropertiesPanel
          selectedObject={selectedObject}
          canvas={canvas}
          onUpdate={() => {
            const slideData = serializeCanvas()
            if (slideData) {
              updateSlide(currentSlideIndex, slideData)
            }
          }}
          readOnly={readOnly}
        />
      </div>
    </div>
  )
}