'use client'

import React from 'react'
import { Palette, Type, Image, Download } from 'lucide-react'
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

interface BrandKitPreviewDialogProps {
  brandKit: BrandKit | null
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function BrandKitPreviewDialog({ 
  brandKit, 
  open, 
  onOpenChange 
}: BrandKitPreviewDialogProps) {
  if (!brandKit) return null

  const handleDownload = async () => {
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
    } catch (error) {
      console.error('Download failed:', error)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[800px] max-h-[90vh]">
        <DialogHeader>
          <div className="flex items-start justify-between">
            <div>
              <DialogTitle className="text-xl">{brandKit.name}</DialogTitle>
              <DialogDescription className="mt-1">
                {brandKit.description}
              </DialogDescription>
            </div>
            
            <div className="flex items-center space-x-1">
              {brandKit.isDefault && (
                <Badge variant="default">Default</Badge>
              )}
              {brandKit.isPublic && (
                <Badge variant="secondary">Public</Badge>
              )}
            </div>
          </div>
        </DialogHeader>

        <Separator />

        <ScrollArea className="max-h-[60vh]">
          <div className="space-y-6">
            {/* Color Palette */}
            <div>
              <div className="flex items-center space-x-2 mb-3">
                <Palette className="h-5 w-5 text-blue-600" />
                <h3 className="text-lg font-semibold">Colors</h3>
              </div>
              
              <div className="space-y-4">
                {/* Primary Colors */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="text-center">
                    <div
                      className="w-16 h-16 rounded-lg border-2 border-gray-200 mx-auto mb-2"
                      style={{ backgroundColor: brandKit.colors.primary }}
                    />
                    <div className="text-sm font-medium">Primary</div>
                    <div className="text-xs text-gray-600">{brandKit.colors.primary}</div>
                  </div>
                  <div className="text-center">
                    <div
                      className="w-16 h-16 rounded-lg border-2 border-gray-200 mx-auto mb-2"
                      style={{ backgroundColor: brandKit.colors.secondary }}
                    />
                    <div className="text-sm font-medium">Secondary</div>
                    <div className="text-xs text-gray-600">{brandKit.colors.secondary}</div>
                  </div>
                  <div className="text-center">
                    <div
                      className="w-16 h-16 rounded-lg border-2 border-gray-200 mx-auto mb-2"
                      style={{ backgroundColor: brandKit.colors.accent }}
                    />
                    <div className="text-sm font-medium">Accent</div>
                    <div className="text-xs text-gray-600">{brandKit.colors.accent}</div>
                  </div>
                  <div className="text-center">
                    <div
                      className="w-16 h-16 rounded-lg border-2 border-gray-200 mx-auto mb-2"
                      style={{ backgroundColor: brandKit.colors.text }}
                    />
                    <div className="text-sm font-medium">Text</div>
                    <div className="text-xs text-gray-600">{brandKit.colors.text}</div>
                  </div>
                </div>

                {/* Extended Palette */}
                <div>
                  <div className="text-sm font-medium mb-2">Extended Palette</div>
                  <div className="flex flex-wrap gap-2">
                    {brandKit.colors.palette.map((color, index) => (
                      <div key={index} className="text-center">
                        <div
                          className="w-12 h-12 rounded border-2 border-gray-200"
                          style={{ backgroundColor: color }}
                          title={color}
                        />
                        <div className="text-xs text-gray-600 mt-1">{color}</div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            <Separator />

            {/* Typography */}
            <div>
              <div className="flex items-center space-x-2 mb-3">
                <Type className="h-5 w-5 text-green-600" />
                <h3 className="text-lg font-semibold">Typography</h3>
              </div>
              
              <div className="space-y-4">
                <div className="grid gap-4">
                  <div className="border rounded-lg p-4">
                    <div className="text-sm font-medium text-gray-600 mb-2">Primary Font</div>
                    <div 
                      className="text-2xl font-medium mb-1"
                      style={{ fontFamily: brandKit.fonts.primary.family }}
                    >
                      {brandKit.fonts.primary.family}
                    </div>
                    <div className="text-sm text-gray-600">
                      Weights: {brandKit.fonts.primary.weights.join(', ')}
                    </div>
                    <div 
                      className="mt-2 text-gray-700"
                      style={{ fontFamily: brandKit.fonts.primary.family }}
                    >
                      The quick brown fox jumps over the lazy dog
                    </div>
                  </div>

                  <div className="border rounded-lg p-4">
                    <div className="text-sm font-medium text-gray-600 mb-2">Heading Font</div>
                    <div 
                      className="text-2xl font-bold mb-1"
                      style={{ fontFamily: brandKit.fonts.heading.family }}
                    >
                      {brandKit.fonts.heading.family}
                    </div>
                    <div className="text-sm text-gray-600">
                      Weights: {brandKit.fonts.heading.weights.join(', ')}
                    </div>
                    <div 
                      className="mt-2 text-xl font-bold text-gray-700"
                      style={{ fontFamily: brandKit.fonts.heading.family }}
                    >
                      Sample Heading Text
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <Separator />

            {/* Logos and Assets */}
            <div>
              <div className="flex items-center space-x-2 mb-3">
                <Image className="h-5 w-5 text-purple-600" />
                <h3 className="text-lg font-semibold">Logos & Assets</h3>
              </div>
              
              <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                {brandKit.logos.primary && (
                  <div className="border rounded-lg p-4 text-center">
                    <img
                      src={brandKit.logos.primary}
                      alt="Primary logo"
                      className="h-16 w-auto mx-auto mb-2 object-contain"
                    />
                    <div className="text-sm font-medium">Primary Logo</div>
                  </div>
                )}
                
                {brandKit.logos.icon && (
                  <div className="border rounded-lg p-4 text-center">
                    <img
                      src={brandKit.logos.icon}
                      alt="Icon"
                      className="h-16 w-16 mx-auto mb-2 object-contain"
                    />
                    <div className="text-sm font-medium">Icon</div>
                  </div>
                )}

                {brandKit.logos.secondary && (
                  <div className="border rounded-lg p-4 text-center">
                    <img
                      src={brandKit.logos.secondary}
                      alt="Secondary logo"
                      className="h-16 w-auto mx-auto mb-2 object-contain"
                    />
                    <div className="text-sm font-medium">Secondary Logo</div>
                  </div>
                )}
              </div>

              {brandKit.logos.variations.length > 0 && (
                <div className="mt-4">
                  <div className="text-sm font-medium mb-2">Logo Variations ({brandKit.logos.variations.length})</div>
                  <div className="grid grid-cols-4 md:grid-cols-6 gap-2">
                    {brandKit.logos.variations.map((variation, index) => (
                      <div key={index} className="border rounded p-2">
                        <img
                          src={variation}
                          alt={`Variation ${index + 1}`}
                          className="w-full h-12 object-contain"
                        />
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <Separator />

            {/* Guidelines */}
            <div>
              <h3 className="text-lg font-semibold mb-3">Design Guidelines</h3>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="border rounded-lg p-4">
                  <div className="text-sm font-medium mb-2">Spacing Scale</div>
                  <div className="space-y-1">
                    {brandKit.guidelines.spacing.map((space, index) => (
                      <div key={index} className="flex items-center space-x-2">
                        <div
                          className="bg-blue-200 h-4"
                          style={{ width: space }}
                        />
                        <span className="text-xs text-gray-600">{space}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="border rounded-lg p-4">
                  <div className="text-sm font-medium mb-2">Border Radius</div>
                  <div
                    className="w-16 h-16 bg-gray-200 mb-2"
                    style={{ borderRadius: brandKit.guidelines.borderRadius }}
                  />
                  <div className="text-xs text-gray-600">{brandKit.guidelines.borderRadius}</div>
                </div>
              </div>
            </div>

            {/* Metadata */}
            <div className="text-sm text-gray-600 space-y-1">
              <div>Created by: {brandKit.createdBy}</div>
              <div>Created: {new Date(brandKit.createdAt).toLocaleDateString()}</div>
              <div>Last updated: {new Date(brandKit.updatedAt).toLocaleDateString()}</div>
            </div>
          </div>
        </ScrollArea>

        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Close
          </Button>
          <Button onClick={handleDownload}>
            <Download className="h-4 w-4 mr-2" />
            Download Brand Kit
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}