'use client'

import React, { useRef } from 'react'
import { 
  Type, 
  Image, 
  Square, 
  Circle, 
  Trash2, 
  Undo, 
  Redo, 
  Save, 
  Download,
  Users,
  Wifi,
  WifiOff
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import { 
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger 
} from '@/components/ui/dropdown-menu'
import { Badge } from '@/components/ui/badge'
import { tracking } from '@/lib/observability'

interface EditorToolbarProps {
  onAddText: () => void
  onAddImage: (file: File) => void
  onAddShape: (shapeType: 'rectangle' | 'circle') => void
  onDelete: () => void
  onUndo: () => void
  onRedo: () => void
  onSave?: () => void
  onExport?: (format: 'pptx' | 'pdf') => void
  canUndo: boolean
  canRedo: boolean
  hasSelection: boolean
  readOnly: boolean
  isConnected: boolean
  collaborators: Array<{ id: string; name: string; color: string }>
}

export function EditorToolbar({
  onAddText,
  onAddImage,
  onAddShape,
  onDelete,
  onUndo,
  onRedo,
  onSave,
  onExport,
  canUndo,
  canRedo,
  hasSelection,
  readOnly,
  isConnected,
  collaborators
}: EditorToolbarProps) {
  const fileInputRef = useRef<HTMLInputElement>(null)

  const handleImageUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file && file.type.startsWith('image/')) {
      onAddImage(file)
      // Reset input so same file can be selected again
      event.target.value = ''
    }
  }

  const handleExport = (format: 'pptx' | 'pdf') => {
    if (onExport) {
      onExport(format)
      tracking.trackUserAction('presentation_exported', { format })
    }
  }

  return (
    <div className="flex items-center justify-between p-4 bg-white border-b border-gray-200">
      {/* Main Tools */}
      <div className="flex items-center space-x-2">
        {/* Undo/Redo */}
        <div className="flex items-center space-x-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={onUndo}
            disabled={!canUndo || readOnly}
            title="Undo (Ctrl+Z)"
          >
            <Undo className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={onRedo}
            disabled={!canRedo || readOnly}
            title="Redo (Ctrl+Y)"
          >
            <Redo className="h-4 w-4" />
          </Button>
        </div>

        <Separator orientation="vertical" className="h-6" />

        {/* Add Elements */}
        {!readOnly && (
          <>
            <Button
              variant="ghost"
              size="sm"
              onClick={onAddText}
              title="Add Text (T)"
            >
              <Type className="h-4 w-4" />
              <span className="ml-1 hidden sm:inline">Text</span>
            </Button>

            <Button
              variant="ghost"
              size="sm"
              onClick={() => fileInputRef.current?.click()}
              title="Add Image"
            >
              <Image className="h-4 w-4" />
              <span className="ml-1 hidden sm:inline">Image</span>
            </Button>

            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="sm" title="Add Shape">
                  <Square className="h-4 w-4" />
                  <span className="ml-1 hidden sm:inline">Shape</span>
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent>
                <DropdownMenuItem onClick={() => onAddShape('rectangle')}>
                  <Square className="h-4 w-4 mr-2" />
                  Rectangle
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => onAddShape('circle')}>
                  <Circle className="h-4 w-4 mr-2" />
                  Circle
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>

            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={handleImageUpload}
              className="hidden"
            />

            <Separator orientation="vertical" className="h-6" />

            {/* Delete */}
            <Button
              variant="ghost"
              size="sm"
              onClick={onDelete}
              disabled={!hasSelection}
              title="Delete Selected (Delete)"
              className="text-red-600 hover:text-red-700 hover:bg-red-50"
            >
              <Trash2 className="h-4 w-4" />
            </Button>
          </>
        )}
      </div>

      {/* Right Side Tools */}
      <div className="flex items-center space-x-2">
        {/* Collaboration Status */}
        <div className="flex items-center space-x-2">
          {isConnected ? (
            <Wifi className="h-4 w-4 text-green-600" title="Connected" />
          ) : (
            <WifiOff className="h-4 w-4 text-red-600" title="Disconnected" />
          )}
          
          {collaborators.length > 0 && (
            <div className="flex items-center space-x-1">
              <Users className="h-4 w-4 text-gray-600" />
              <Badge variant="secondary">
                {collaborators.length}
              </Badge>
            </div>
          )}
        </div>

        <Separator orientation="vertical" className="h-6" />

        {/* Save */}
        {onSave && (
          <Button
            variant="ghost"
            size="sm"
            onClick={onSave}
            title="Save (Ctrl+S)"
          >
            <Save className="h-4 w-4" />
            <span className="ml-1 hidden sm:inline">Save</span>
          </Button>
        )}

        {/* Export */}
        {onExport && (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="default" size="sm">
                <Download className="h-4 w-4" />
                <span className="ml-1 hidden sm:inline">Export</span>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={() => handleExport('pptx')}>
                Export as PowerPoint (.pptx)
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => handleExport('pdf')}>
                Export as PDF (.pdf)
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        )}
      </div>
    </div>
  )
}