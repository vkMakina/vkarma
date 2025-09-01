'use client'

import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import { 
  Search, 
  Plus, 
  Filter, 
  Grid3x3, 
  List,
  Star,
  Download,
  Edit,
  Trash2,
  Eye,
  Copy
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardFooter } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue 
} from '@/components/ui/select'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { CreateTemplateDialog } from './create-template-dialog'
import { TemplatePreviewDialog } from './template-preview-dialog'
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

interface TemplateLibraryProps {
  onSelectTemplate?: (template: Template) => void
  selectionMode?: boolean
}

export function TemplateLibrary({ onSelectTemplate, selectionMode = false }: TemplateLibraryProps) {
  const queryClient = useQueryClient()
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid')
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedCategory, setSelectedCategory] = useState<string>('all')
  const [sortBy, setSortBy] = useState<string>('popularity')
  const [showCreateDialog, setShowCreateDialog] = useState(false)
  const [previewTemplate, setPreviewTemplate] = useState<Template | null>(null)

  // Load templates
  const { data: templates = [], isLoading, error } = useQuery(
    ['templates', { search: searchQuery, category: selectedCategory, sort: sortBy }],
    async () => {
      const params = new URLSearchParams({
        ...(searchQuery && { search: searchQuery }),
        ...(selectedCategory !== 'all' && { category: selectedCategory }),
        sort: sortBy
      })
      
      const response = await fetch(`/api/templates?${params}`)
      if (!response.ok) {
        throw new Error('Failed to load templates')
      }
      return response.json()
    },
    {
      staleTime: 5 * 60 * 1000, // 5 minutes
    }
  )

  // Load categories
  const { data: categories = [] } = useQuery(
    'template-categories',
    async () => {
      const response = await fetch('/api/templates/categories')
      if (!response.ok) {
        throw new Error('Failed to load categories')
      }
      return response.json()
    }
  )

  // Duplicate template mutation
  const duplicateTemplateMutation = useMutation(
    async (templateId: string) => {
      const response = await fetch(`/api/templates/${templateId}/duplicate`, {
        method: 'POST'
      })
      if (!response.ok) {
        throw new Error('Failed to duplicate template')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries('templates')
      }
    }
  )

  // Delete template mutation
  const deleteTemplateMutation = useMutation(
    async (templateId: string) => {
      const response = await fetch(`/api/templates/${templateId}`, {
        method: 'DELETE'
      })
      if (!response.ok) {
        throw new Error('Failed to delete template')
      }
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries('templates')
      }
    }
  )

  const handleTemplateAction = (action: string, template: Template) => {
    switch (action) {
      case 'preview':
        setPreviewTemplate(template)
        tracking.trackUserAction('template_previewed', { template_id: template.id })
        break
      case 'use':
        if (onSelectTemplate) {
          onSelectTemplate(template)
          tracking.trackUserAction('template_selected', { template_id: template.id })
        }
        break
      case 'duplicate':
        duplicateTemplateMutation.mutate(template.id)
        tracking.trackUserAction('template_duplicated', { template_id: template.id })
        break
      case 'edit':
        // Navigate to template editor
        window.open(`/templates/${template.id}/edit`, '_blank')
        tracking.trackUserAction('template_edit_started', { template_id: template.id })
        break
      case 'delete':
        if (confirm('Are you sure you want to delete this template?')) {
          deleteTemplateMutation.mutate(template.id)
          tracking.trackUserAction('template_deleted', { template_id: template.id })
        }
        break
    }
  }

  const TemplateCard = ({ template }: { template: Template }) => (
    <Card className="group hover:shadow-lg transition-shadow cursor-pointer">
      <div className="relative">
        <img
          src={template.thumbnail}
          alt={template.name}
          className="w-full h-40 object-cover rounded-t-lg"
        />
        
        {/* Overlay actions */}
        <div className="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-50 transition-all rounded-t-lg flex items-center justify-center opacity-0 group-hover:opacity-100">
          <div className="flex space-x-2">
            <Button
              size="sm"
              variant="secondary"
              onClick={() => handleTemplateAction('preview', template)}
            >
              <Eye className="h-4 w-4" />
            </Button>
            {selectionMode ? (
              <Button
                size="sm"
                onClick={() => handleTemplateAction('use', template)}
              >
                Select
              </Button>
            ) : (
              <Button
                size="sm"
                onClick={() => handleTemplateAction('use', template)}
              >
                <Plus className="h-4 w-4" />
              </Button>
            )}
          </div>
        </div>

        {/* Badges */}
        <div className="absolute top-2 left-2 flex space-x-1">
          {template.isOfficial && (
            <Badge variant="default" className="bg-blue-600">
              Official
            </Badge>
          )}
          {template.isPublic && (
            <Badge variant="secondary">
              Public
            </Badge>
          )}
        </div>

        {/* Rating */}
        <div className="absolute top-2 right-2 flex items-center space-x-1 bg-black bg-opacity-50 text-white px-2 py-1 rounded text-xs">
          <Star className="h-3 w-3 fill-current" />
          <span>{template.rating.toFixed(1)}</span>
        </div>
      </div>

      <CardContent className="p-4">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <h3 className="font-semibold text-sm mb-1 line-clamp-1">
              {template.name}
            </h3>
            <p className="text-xs text-gray-600 line-clamp-2 mb-2">
              {template.description}
            </p>
            <div className="flex items-center space-x-2 text-xs text-gray-500">
              <span>{template.usageCount} uses</span>
              <span>•</span>
              <span>{template.layouts.length} layouts</span>
            </div>
          </div>

          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                <span className="sr-only">Open menu</span>
                <span className="h-4 w-4">⋯</span>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={() => handleTemplateAction('preview', template)}>
                <Eye className="h-4 w-4 mr-2" />
                Preview
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => handleTemplateAction('duplicate', template)}>
                <Copy className="h-4 w-4 mr-2" />
                Duplicate
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => handleTemplateAction('edit', template)}>
                <Edit className="h-4 w-4 mr-2" />
                Edit
              </DropdownMenuItem>
              <DropdownMenuItem 
                onClick={() => handleTemplateAction('delete', template)}
                className="text-red-600"
              >
                <Trash2 className="h-4 w-4 mr-2" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>

        {/* Tags */}
        <div className="flex flex-wrap gap-1 mt-2">
          {template.tags.slice(0, 3).map((tag) => (
            <Badge key={tag} variant="outline" className="text-xs">
              {tag}
            </Badge>
          ))}
          {template.tags.length > 3 && (
            <Badge variant="outline" className="text-xs">
              +{template.tags.length - 3}
            </Badge>
          )}
        </div>
      </CardContent>
    </Card>
  )

  const TemplateListItem = ({ template }: { template: Template }) => (
    <Card className="group hover:shadow-md transition-shadow">
      <CardContent className="p-4">
        <div className="flex items-center space-x-4">
          <img
            src={template.thumbnail}
            alt={template.name}
            className="w-16 h-12 object-cover rounded"
          />
          
          <div className="flex-1">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="font-semibold text-sm mb-1">
                  {template.name}
                </h3>
                <p className="text-xs text-gray-600 mb-1">
                  {template.description}
                </p>
                <div className="flex items-center space-x-2 text-xs text-gray-500">
                  <span>{template.usageCount} uses</span>
                  <span>•</span>
                  <span>{template.layouts.length} layouts</span>
                  <span>•</span>
                  <div className="flex items-center space-x-1">
                    <Star className="h-3 w-3 fill-current" />
                    <span>{template.rating.toFixed(1)}</span>
                  </div>
                </div>
              </div>

              <div className="flex items-center space-x-2">
                {template.isOfficial && (
                  <Badge variant="default" className="bg-blue-600">
                    Official
                  </Badge>
                )}
                
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => handleTemplateAction('preview', template)}
                >
                  Preview
                </Button>
                
                <Button
                  size="sm"
                  onClick={() => handleTemplateAction('use', template)}
                >
                  {selectionMode ? 'Select' : 'Use'}
                </Button>
              </div>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  )

  if (error) {
    return (
      <div className="text-center py-8">
        <div className="text-red-600 mb-2">Failed to load templates</div>
        <Button onClick={() => window.location.reload()}>
          Try Again
        </Button>
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Template Library</h1>
          <p className="text-gray-600 mt-1">
            Choose from {templates.length} professional templates
          </p>
        </div>
        
        <Button onClick={() => setShowCreateDialog(true)}>
          <Plus className="h-4 w-4 mr-2" />
          Create Template
        </Button>
      </div>

      {/* Filters */}
      <div className="flex items-center space-x-4 mb-6">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
          <Input
            placeholder="Search templates..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10"
          />
        </div>

        <Select value={selectedCategory} onValueChange={setSelectedCategory}>
          <SelectTrigger className="w-48">
            <SelectValue placeholder="Category" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Categories</SelectItem>
            {categories.map((category: string) => (
              <SelectItem key={category} value={category}>
                {category.charAt(0).toUpperCase() + category.slice(1)}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={sortBy} onValueChange={setSortBy}>
          <SelectTrigger className="w-48">
            <SelectValue placeholder="Sort by" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="popularity">Most Popular</SelectItem>
            <SelectItem value="newest">Newest</SelectItem>
            <SelectItem value="rating">Highest Rated</SelectItem>
            <SelectItem value="name">Name A-Z</SelectItem>
          </SelectContent>
        </Select>

        <div className="flex items-center space-x-1">
          <Button
            variant={viewMode === 'grid' ? 'default' : 'outline'}
            size="sm"
            onClick={() => setViewMode('grid')}
          >
            <Grid3x3 className="h-4 w-4" />
          </Button>
          <Button
            variant={viewMode === 'list' ? 'default' : 'outline'}
            size="sm"
            onClick={() => setViewMode('list')}
          >
            <List className="h-4 w-4" />
          </Button>
        </div>
      </div>

      {/* Templates Grid/List */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <Card key={i} className="animate-pulse">
              <div className="w-full h-40 bg-gray-200 rounded-t-lg" />
              <CardContent className="p-4">
                <div className="h-4 bg-gray-200 rounded mb-2" />
                <div className="h-3 bg-gray-200 rounded mb-2" />
                <div className="h-3 bg-gray-200 rounded w-3/4" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <div className={
          viewMode === 'grid'
            ? 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6'
            : 'space-y-4'
        }>
          {templates.map((template) => (
            viewMode === 'grid' ? (
              <TemplateCard key={template.id} template={template} />
            ) : (
              <TemplateListItem key={template.id} template={template} />
            )
          ))}
        </div>
      )}

      {templates.length === 0 && !isLoading && (
        <div className="text-center py-12">
          <div className="text-gray-500 mb-4">No templates found</div>
          <Button onClick={() => setSearchQuery('')}>
            Clear Search
          </Button>
        </div>
      )}

      {/* Dialogs */}
      <CreateTemplateDialog
        open={showCreateDialog}
        onOpenChange={setShowCreateDialog}
        onSuccess={() => queryClient.invalidateQueries('templates')}
      />
      
      <TemplatePreviewDialog
        template={previewTemplate}
        open={!!previewTemplate}
        onOpenChange={(open) => !open && setPreviewTemplate(null)}
        onUse={onSelectTemplate}
      />
    </div>
  )
}