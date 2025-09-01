'use client'

import React from 'react'
import { Star, Download, Copy, Eye, Calendar, User } from 'lucide-react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import { ScrollArea } from '@/components/ui/scroll-area'
import { tracking } from '@/lib/observability'

interface Template {
  id: string
  name: string
  description: string
  category: string
  tags: string[]
  thumbnail: string
  layouts: any[]
  createdBy: string
  isPublic: boolean
  isOfficial: boolean
  usageCount: number
  rating: number
  createdAt: string
  updatedAt: string
}

interface TemplatePreviewDialogProps {
  template: Template | null
  open: boolean
  onOpenChange: (open: boolean) => void
  onUse?: (template: Template) => void
}

export function TemplatePreviewDialog({ 
  template, 
  open, 
  onOpenChange, 
  onUse 
}: TemplatePreviewDialogProps) {
  if (!template) return null

  const handleUseTemplate = () => {
    if (onUse) {
      onUse(template)
      tracking.trackUserAction('template_used_from_preview', { template_id: template.id })
    }
    onOpenChange(false)
  }

  const handleDownloadTemplate = async () => {
    try {
      const response = await fetch(`/api/templates/${template.id}/download`)
      if (!response.ok) {
        throw new Error('Download failed')
      }
      
      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${template.name}.vkarma`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      window.URL.revokeObjectURL(url)

      tracking.trackUserAction('template_downloaded', { template_id: template.id })
    } catch (error) {
      console.error('Download failed:', error)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[800px] max-h-[90vh]">
        <DialogHeader>
          <div className="flex items-start space-x-4">
            <img
              src={template.thumbnail}
              alt={template.name}
              className="w-24 h-18 object-cover rounded-lg"
            />
            <div className="flex-1">
              <div className="flex items-start justify-between">
                <div>
                  <DialogTitle className="text-xl">{template.name}</DialogTitle>
                  <DialogDescription className="mt-1">
                    {template.description}
                  </DialogDescription>
                </div>
                
                <div className="flex items-center space-x-1">
                  {template.isOfficial && (
                    <Badge variant="default" className="bg-blue-600">
                      Official
                    </Badge>
                  )}
                  {template.isPublic && (
                    <Badge variant="secondary">Public</Badge>
                  )}
                </div>
              </div>

              <div className="flex items-center space-x-4 mt-3 text-sm text-gray-600">
                <div className="flex items-center space-x-1">
                  <Star className="h-4 w-4 fill-current text-yellow-500" />
                  <span>{template.rating.toFixed(1)} rating</span>
                </div>
                <div className="flex items-center space-x-1">
                  <Download className="h-4 w-4" />
                  <span>{template.usageCount} uses</span>
                </div>
                <div className="flex items-center space-x-1">
                  <Eye className="h-4 w-4" />
                  <span>{template.layouts.length} layouts</span>
                </div>
              </div>
            </div>
          </div>
        </DialogHeader>

        <Separator />

        <ScrollArea className="max-h-[60vh]">
          <div className="space-y-6">
            {/* Template Details */}
            <div className="grid grid-cols-2 gap-6">
              <div>
                <h4 className="font-semibold mb-2">Category</h4>
                <Badge variant="outline">
                  {template.category.charAt(0).toUpperCase() + template.category.slice(1)}
                </Badge>
              </div>

              <div>
                <h4 className="font-semibold mb-2">Created By</h4>
                <div className="flex items-center space-x-2">
                  <User className="h-4 w-4 text-gray-500" />
                  <span className="text-sm">{template.createdBy}</span>
                </div>
              </div>

              <div>
                <h4 className="font-semibold mb-2">Created</h4>
                <div className="flex items-center space-x-2">
                  <Calendar className="h-4 w-4 text-gray-500" />
                  <span className="text-sm">
                    {new Date(template.createdAt).toLocaleDateString()}
                  </span>
                </div>
              </div>

              <div>
                <h4 className="font-semibold mb-2">Last Updated</h4>
                <div className="flex items-center space-x-2">
                  <Calendar className="h-4 w-4 text-gray-500" />
                  <span className="text-sm">
                    {new Date(template.updatedAt).toLocaleDateString()}
                  </span>
                </div>
              </div>
            </div>

            {/* Tags */}
            {template.tags.length > 0 && (
              <div>
                <h4 className="font-semibold mb-2">Tags</h4>
                <div className="flex flex-wrap gap-2">
                  {template.tags.map((tag) => (
                    <Badge key={tag} variant="outline">
                      {tag}
                    </Badge>
                  ))}
                </div>
              </div>
            )}

            {/* Layout Previews */}
            <div>
              <h4 className="font-semibold mb-3">Available Layouts ({template.layouts.length})</h4>
              <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                {template.layouts.map((layout, index) => (
                  <div
                    key={index}
                    className="border rounded-lg p-2 hover:border-blue-300 transition-colors"
                  >
                    <div className="aspect-video bg-gray-100 rounded mb-2 flex items-center justify-center">
                      {layout.preview ? (
                        <img
                          src={layout.preview}
                          alt={`Layout ${index + 1}`}
                          className="w-full h-full object-cover rounded"
                        />
                      ) : (
                        <span className="text-xs text-gray-500">
                          Layout {index + 1}
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-center font-medium">
                      {layout.name || `Layout ${index + 1}`}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Usage Statistics */}
            <div>
              <h4 className="font-semibold mb-3">Usage Statistics</h4>
              <div className="bg-gray-50 rounded-lg p-4 space-y-2">
                <div className="flex justify-between text-sm">
                  <span>Total Uses:</span>
                  <span className="font-medium">{template.usageCount}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span>Average Rating:</span>
                  <span className="font-medium">{template.rating.toFixed(1)}/5.0</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span>Template Type:</span>
                  <span className="font-medium">
                    {template.isOfficial ? 'Official' : template.isPublic ? 'Community' : 'Private'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </ScrollArea>

        <DialogFooter className="flex items-center justify-between">
          <div className="flex space-x-2">
            <Button
              variant="outline"
              onClick={handleDownloadTemplate}
              className="flex items-center space-x-2"
            >
              <Download className="h-4 w-4" />
              <span>Download</span>
            </Button>
          </div>

          <div className="flex space-x-2">
            <Button
              variant="outline"
              onClick={() => onOpenChange(false)}
            >
              Close
            </Button>
            {onUse && (
              <Button onClick={handleUseTemplate}>
                Use Template
              </Button>
            )}
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}