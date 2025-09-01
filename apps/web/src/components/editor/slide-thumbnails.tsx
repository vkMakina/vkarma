'use client'

import React from 'react'
import { Plus, Copy, Trash2, MoreVertical } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu'
import { cn } from '@/lib/utils'
import type { Slide } from '@vkarma/slide-ast'

interface SlideThumbnailsProps {
  slides: Slide[]
  currentSlideIndex: number
  onSlideSelect: (index: number) => void
  onSlideAdd: () => void
  onSlideDelete: (index: number) => void
  onSlideDuplicate: (index: number) => void
  readOnly?: boolean
}

export function SlideThumbnails({
  slides,
  currentSlideIndex,
  onSlideSelect,
  onSlideAdd,
  onSlideDelete,
  onSlideDuplicate,
  readOnly = false
}: SlideThumbnailsProps) {
  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-gray-700">Slides</h2>
          {!readOnly && (
            <Button
              variant="ghost"
              size="sm"
              onClick={onSlideAdd}
              title="Add New Slide"
            >
              <Plus className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>

      {/* Slides List */}
      <ScrollArea className="flex-1">
        <div className="p-2 space-y-2">
          {slides.map((slide, index) => (
            <SlideThumbnail
              key={slide.id}
              slide={slide}
              index={index}
              isActive={index === currentSlideIndex}
              onClick={() => onSlideSelect(index)}
              onDuplicate={() => onSlideDuplicate(index)}
              onDelete={() => onSlideDelete(index)}
              readOnly={readOnly}
            />
          ))}
          
          {slides.length === 0 && (
            <div className="text-center text-gray-500 py-8">
              <div className="text-sm">No slides yet</div>
              {!readOnly && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={onSlideAdd}
                  className="mt-2"
                >
                  <Plus className="h-4 w-4 mr-1" />
                  Add First Slide
                </Button>
              )}
            </div>
          )}
        </div>
      </ScrollArea>
    </div>
  )
}

interface SlideThumbnailProps {
  slide: Slide
  index: number
  isActive: boolean
  onClick: () => void
  onDuplicate: () => void
  onDelete: () => void
  readOnly: boolean
}

function SlideThumbnail({
  slide,
  index,
  isActive,
  onClick,
  onDuplicate,
  onDelete,
  readOnly
}: SlideThumbnailProps) {
  const handleContextMenu = (e: React.MouseEvent) => {
    e.preventDefault()
    // Handle right-click context menu if needed
  }

  return (
    <div
      className={cn(
        "group relative bg-white border rounded-lg cursor-pointer hover:border-blue-300 transition-colors",
        isActive ? "border-blue-500 ring-2 ring-blue-200" : "border-gray-200"
      )}
      onClick={onClick}
      onContextMenu={handleContextMenu}
    >
      {/* Slide Preview */}
      <div className="aspect-video bg-gray-50 rounded-t-lg overflow-hidden">
        {slide.content?.thumbnail ? (
          <img
            src={slide.content.thumbnail}
            alt={`Slide ${index + 1}`}
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center text-gray-400">
            <div className="text-xs text-center">
              <div>Slide {index + 1}</div>
              {slide.title && (
                <div className="mt-1 font-medium text-gray-600">
                  {slide.title}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Slide Info */}
      <div className="p-2">
        <div className="flex items-center justify-between">
          <div className="text-xs text-gray-600">
            Slide {index + 1}
          </div>
          
          {!readOnly && (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-6 w-6 p-0 opacity-0 group-hover:opacity-100 transition-opacity"
                >
                  <MoreVertical className="h-3 w-3" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem onClick={onDuplicate}>
                  <Copy className="h-4 w-4 mr-2" />
                  Duplicate Slide
                </DropdownMenuItem>
                <DropdownMenuItem 
                  onClick={onDelete}
                  className="text-red-600 focus:text-red-600"
                >
                  <Trash2 className="h-4 w-4 mr-2" />
                  Delete Slide
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          )}
        </div>
        
        {slide.title && (
          <div className="text-xs font-medium text-gray-800 mt-1 truncate">
            {slide.title}
          </div>
        )}
      </div>

      {/* Active Indicator */}
      {isActive && (
        <div className="absolute top-2 left-2 w-2 h-2 bg-blue-500 rounded-full"></div>
      )}
    </div>
  )
}