'use client'

import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import { 
  Plus, 
  Edit, 
  Trash2, 
  Upload, 
  Palette, 
  Type, 
  Image,
  Copy,
  Download,
  Eye
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { 
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { CreateBrandKitDialog } from './create-brand-kit-dialog'
import { BrandKitPreviewDialog } from './brand-kit-preview-dialog'
import { tracking } from '@/lib/observability'

interface BrandKit {
  id: string
  name: string
  description: string
  colors: {
    primary: string
    secondary: string
    accent: string
    background: string
    text: string
    palette: string[]
  }
  fonts: {
    primary: { family: string; weights: string[] }
    secondary: { family: string; weights: string[] }
    heading: { family: string; weights: string[] }
  }
  logos: {
    primary: string
    secondary?: string
    icon: string
    variations: string[]
  }
  assets: {
    images: string[]
    icons: string[]
    patterns: string[]
  }
  guidelines: {
    spacing: string[]
    borderRadius: string
    shadows: string[]
  }
  isDefault: boolean
  isPublic: boolean
  createdBy: string
  createdAt: string
  updatedAt: string
}

export function BrandKitManager() {
  const queryClient = useQueryClient()
  const [showCreateDialog, setShowCreateDialog] = useState(false)
  const [previewBrandKit, setPreviewBrandKit] = useState<BrandKit | null>(null)

  // Load brand kits
  const { data: brandKits = [], isLoading, error } = useQuery(
    'brand-kits',
    async () => {
      const response = await fetch('/api/brand-kits')
      if (!response.ok) {
        throw new Error('Failed to load brand kits')
      }
      return response.json()
    }
  )

  // Delete brand kit mutation
  const deleteBrandKitMutation = useMutation(
    async (brandKitId: string) => {
      const response = await fetch(`/api/brand-kits/${brandKitId}`, {
        method: 'DELETE'
      })
      if (!response.ok) {
        throw new Error('Failed to delete brand kit')
      }
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries('brand-kits')
      }
    }
  )

  // Duplicate brand kit mutation
  const duplicateBrandKitMutation = useMutation(
    async (brandKitId: string) => {
      const response = await fetch(`/api/brand-kits/${brandKitId}/duplicate`, {
        method: 'POST'
      })
      if (!response.ok) {
        throw new Error('Failed to duplicate brand kit')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries('brand-kits')
      }
    }
  )

  // Set default brand kit mutation
  const setDefaultMutation = useMutation(
    async (brandKitId: string) => {
      const response = await fetch(`/api/brand-kits/${brandKitId}/set-default`, {
        method: 'POST'
      })
      if (!response.ok) {
        throw new Error('Failed to set default brand kit')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries('brand-kits')
      }
    }
  )

  const handleBrandKitAction = (action: string, brandKit: BrandKit) => {
    switch (action) {
      case 'preview':
        setPreviewBrandKit(brandKit)
        tracking.trackUserAction('brand_kit_previewed', { brand_kit_id: brandKit.id })
        break
      case 'edit':
        window.open(`/brand-kits/${brandKit.id}/edit`, '_blank')
        tracking.trackUserAction('brand_kit_edit_started', { brand_kit_id: brandKit.id })
        break
      case 'duplicate':
        duplicateBrandKitMutation.mutate(brandKit.id)
        tracking.trackUserAction('brand_kit_duplicated', { brand_kit_id: brandKit.id })
        break
      case 'set-default':
        setDefaultMutation.mutate(brandKit.id)
        tracking.trackUserAction('brand_kit_set_default', { brand_kit_id: brandKit.id })
        break
      case 'delete':
        if (confirm('Are you sure you want to delete this brand kit?')) {
          deleteBrandKitMutation.mutate(brandKit.id)
          tracking.trackUserAction('brand_kit_deleted', { brand_kit_id: brandKit.id })
        }
        break
    }
  }

  const handleDownload = async (brandKit: BrandKit) => {
    try {
      const response = await fetch(`/api/brand-kits/${brandKit.id}/download`)
      if (!response.ok) {
        throw new Error('Download failed')
      }
      
      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${brandKit.name}-brand-kit.zip`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      window.URL.revokeObjectURL(url)

      tracking.trackUserAction('brand_kit_downloaded', { brand_kit_id: brandKit.id })
    } catch (error) {
      console.error('Download failed:', error)
    }
  }

  const BrandKitCard = ({ brandKit }: { brandKit: BrandKit }) => (
    <Card className="group hover:shadow-lg transition-shadow">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <CardTitle className="text-lg flex items-center space-x-2">
              <span>{brandKit.name}</span>
              {brandKit.isDefault && (
                <Badge variant="default" className="text-xs">
                  Default
                </Badge>
              )}
              {brandKit.isPublic && (
                <Badge variant="secondary" className="text-xs">
                  Public
                </Badge>
              )}
            </CardTitle>
            <p className="text-sm text-gray-600 mt-1">
              {brandKit.description}
            </p>
          </div>

          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                <span className="sr-only">Open menu</span>
                <span className="h-4 w-4">⋯</span>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={() => handleBrandKitAction('preview', brandKit)}>
                <Eye className="h-4 w-4 mr-2" />
                Preview
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => handleBrandKitAction('edit', brandKit)}>
                <Edit className="h-4 w-4 mr-2" />
                Edit
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => handleBrandKitAction('duplicate', brandKit)}>
                <Copy className="h-4 w-4 mr-2" />
                Duplicate
              </DropdownMenuItem>
              {!brandKit.isDefault && (
                <DropdownMenuItem onClick={() => handleBrandKitAction('set-default', brandKit)}>
                  <Badge className="h-4 w-4 mr-2" />
                  Set as Default
                </DropdownMenuItem>
              )}
              <DropdownMenuItem onClick={() => handleDownload(brandKit)}>
                <Download className="h-4 w-4 mr-2" />
                Download
              </DropdownMenuItem>
              <DropdownMenuItem 
                onClick={() => handleBrandKitAction('delete', brandKit)}
                className="text-red-600"
              >
                <Trash2 className="h-4 w-4 mr-2" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Color Palette */}
        <div>
          <div className="flex items-center space-x-1 text-sm font-medium text-gray-700 mb-2">
            <Palette className="h-4 w-4" />
            <span>Colors</span>
          </div>
          <div className="flex space-x-2">
            {brandKit.colors.palette.slice(0, 5).map((color, index) => (
              <div
                key={index}
                className="w-8 h-8 rounded-full border-2 border-gray-200"
                style={{ backgroundColor: color }}
                title={color}
              />
            ))}
            {brandKit.colors.palette.length > 5 && (
              <div className="w-8 h-8 rounded-full border-2 border-gray-200 bg-gray-100 flex items-center justify-center text-xs text-gray-600">
                +{brandKit.colors.palette.length - 5}
              </div>
            )}
          </div>
        </div>

        {/* Typography */}
        <div>
          <div className="flex items-center space-x-1 text-sm font-medium text-gray-700 mb-2">
            <Type className="h-4 w-4" />
            <span>Typography</span>
          </div>
          <div className="space-y-1">
            <div className="text-sm">
              <span className="text-gray-600">Primary:</span>{' '}
              <span style={{ fontFamily: brandKit.fonts.primary.family }}>
                {brandKit.fonts.primary.family}
              </span>
            </div>
            <div className="text-sm">
              <span className="text-gray-600">Heading:</span>{' '}
              <span style={{ fontFamily: brandKit.fonts.heading.family }}>
                {brandKit.fonts.heading.family}
              </span>
            </div>
          </div>
        </div>

        {/* Logos */}
        <div>
          <div className="flex items-center space-x-1 text-sm font-medium text-gray-700 mb-2">
            <Image className="h-4 w-4" />
            <span>Logos</span>
          </div>
          <div className="flex space-x-2">
            {brandKit.logos.primary && (
              <img
                src={brandKit.logos.primary}
                alt="Primary logo"
                className="h-8 w-auto max-w-16 object-contain bg-gray-50 rounded border"
              />
            )}
            {brandKit.logos.icon && (
              <img
                src={brandKit.logos.icon}
                alt="Icon"
                className="h-8 w-8 object-contain bg-gray-50 rounded border"
              />
            )}
            {brandKit.logos.variations.length > 0 && (
              <div className="h-8 w-8 bg-gray-100 rounded border flex items-center justify-center text-xs text-gray-600">
                +{brandKit.logos.variations.length}
              </div>
            )}
          </div>
        </div>

        {/* Actions */}
        <div className="flex space-x-2 pt-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => handleBrandKitAction('preview', brandKit)}
            className="flex-1"
          >
            <Eye className="h-4 w-4 mr-1" />
            Preview
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => handleBrandKitAction('edit', brandKit)}
            className="flex-1"
          >
            <Edit className="h-4 w-4 mr-1" />
            Edit
          </Button>
        </div>
      </CardContent>
    </Card>
  )

  if (error) {
    return (
      <div className="text-center py-8">
        <div className="text-red-600 mb-2">Failed to load brand kits</div>
        <Button onClick={() => window.location.reload()}>
          Try Again
        </Button>
      </div>
    )
  }

  return (
    <div className="max-w-6xl mx-auto p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Brand Kit Manager</h1>
          <p className="text-gray-600 mt-1">
            Manage your organization's brand assets and guidelines
          </p>
        </div>
        
        <Button onClick={() => setShowCreateDialog(true)}>
          <Plus className="h-4 w-4 mr-2" />
          Create Brand Kit
        </Button>
      </div>

      {/* Brand Kits Grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <Card key={i} className="animate-pulse">
              <CardHeader>
                <div className="h-6 bg-gray-200 rounded mb-2" />
                <div className="h-4 bg-gray-200 rounded w-3/4" />
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex space-x-2">
                    {Array.from({ length: 5 }).map((_, j) => (
                      <div key={j} className="w-8 h-8 bg-gray-200 rounded-full" />
                    ))}
                  </div>
                  <div className="h-4 bg-gray-200 rounded" />
                  <div className="h-4 bg-gray-200 rounded" />
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {brandKits.map((brandKit) => (
            <BrandKitCard key={brandKit.id} brandKit={brandKit} />
          ))}
        </div>
      )}

      {brandKits.length === 0 && !isLoading && (
        <div className="text-center py-12">
          <Palette className="h-12 w-12 text-gray-400 mx-auto mb-4" />
          <div className="text-gray-500 mb-4">No brand kits found</div>
          <Button onClick={() => setShowCreateDialog(true)}>
            <Plus className="h-4 w-4 mr-2" />
            Create Your First Brand Kit
          </Button>
        </div>
      )}

      {/* Dialogs */}
      <CreateBrandKitDialog
        open={showCreateDialog}
        onOpenChange={setShowCreateDialog}
        onSuccess={() => queryClient.invalidateQueries('brand-kits')}
      />
      
      <BrandKitPreviewDialog
        brandKit={previewBrandKit}
        open={!!previewBrandKit}
        onOpenChange={(open) => !open && setPreviewBrandKit(null)}
      />
    </div>
  )
}