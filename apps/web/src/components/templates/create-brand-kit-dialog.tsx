'use client'

import React, { useState } from 'react'
import { useMutation } from 'react-query'
import { Upload, X, Palette, Type, Image } from 'lucide-react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue 
} from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import { ColorPicker } from '@/components/ui/color-picker'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { tracking } from '@/lib/observability'

interface CreateBrandKitDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess: () => void
}

export function CreateBrandKitDialog({ open, onOpenChange, onSuccess }: CreateBrandKitDialogProps) {
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    colors: {
      primary: '#3b82f6',
      secondary: '#64748b',
      accent: '#f59e0b',
      background: '#ffffff',
      text: '#1f2937',
      palette: ['#3b82f6', '#64748b', '#f59e0b', '#ef4444', '#10b981']
    },
    fonts: {
      primary: { family: 'Inter', weights: ['400', '500', '600', '700'] },
      secondary: { family: 'Arial', weights: ['400', '700'] },
      heading: { family: 'Inter', weights: ['600', '700'] }
    },
    logos: {
      primary: null as File | null,
      icon: null as File | null,
      variations: [] as File[]
    },
    guidelines: {
      spacing: ['4px', '8px', '16px', '24px', '32px'],
      borderRadius: '8px',
      shadows: ['0 1px 3px rgba(0,0,0,0.1)', '0 4px 6px rgba(0,0,0,0.1)']
    },
    isDefault: false,
    isPublic: false
  })

  const createBrandKitMutation = useMutation(
    async (data: FormData) => {
      const response = await fetch('/api/brand-kits', {
        method: 'POST',
        body: data
      })
      if (!response.ok) {
        throw new Error('Failed to create brand kit')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        onSuccess()
        onOpenChange(false)
        resetForm()
        tracking.trackUserAction('brand_kit_created', {
          is_public: formData.isPublic,
          is_default: formData.isDefault,
          color_count: formData.colors.palette.length
        })
      }
    }
  )

  const resetForm = () => {
    setFormData({
      name: '',
      description: '',
      colors: {
        primary: '#3b82f6',
        secondary: '#64748b',
        accent: '#f59e0b',
        background: '#ffffff',
        text: '#1f2937',
        palette: ['#3b82f6', '#64748b', '#f59e0b', '#ef4444', '#10b981']
      },
      fonts: {
        primary: { family: 'Inter', weights: ['400', '500', '600', '700'] },
        secondary: { family: 'Arial', weights: ['400', '700'] },
        heading: { family: 'Inter', weights: ['600', '700'] }
      },
      logos: {
        primary: null,
        icon: null,
        variations: []
      },
      guidelines: {
        spacing: ['4px', '8px', '16px', '24px', '32px'],
        borderRadius: '8px',
        shadows: ['0 1px 3px rgba(0,0,0,0.1)', '0 4px 6px rgba(0,0,0,0.1)']
      },
      isDefault: false,
      isPublic: false
    })
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    
    const data = new FormData()
    data.append('name', formData.name)
    data.append('description', formData.description)
    data.append('colors', JSON.stringify(formData.colors))
    data.append('fonts', JSON.stringify(formData.fonts))
    data.append('guidelines', JSON.stringify(formData.guidelines))
    data.append('isDefault', formData.isDefault.toString())
    data.append('isPublic', formData.isPublic.toString())
    
    if (formData.logos.primary) {
      data.append('primaryLogo', formData.logos.primary)
    }
    if (formData.logos.icon) {
      data.append('iconLogo', formData.logos.icon)
    }

    createBrandKitMutation.mutate(data)
  }

  const handleColorChange = (key: string, color: string) => {
    setFormData(prev => ({
      ...prev,
      colors: {
        ...prev.colors,
        [key]: color
      }
    }))
  }

  const addColorToPalette = (color: string) => {
    if (!formData.colors.palette.includes(color)) {
      setFormData(prev => ({
        ...prev,
        colors: {
          ...prev.colors,
          palette: [...prev.colors.palette, color]
        }
      }))
    }
  }

  const removeColorFromPalette = (index: number) => {
    setFormData(prev => ({
      ...prev,
      colors: {
        ...prev.colors,
        palette: prev.colors.palette.filter((_, i) => i !== index)
      }
    }))
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[600px] max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Create Brand Kit</DialogTitle>
          <DialogDescription>
            Create a comprehensive brand kit with colors, fonts, and assets.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit}>
          <Tabs defaultValue="general" className="space-y-4">
            <TabsList className="grid w-full grid-cols-4">
              <TabsTrigger value="general">General</TabsTrigger>
              <TabsTrigger value="colors">Colors</TabsTrigger>
              <TabsTrigger value="typography">Typography</TabsTrigger>
              <TabsTrigger value="assets">Assets</TabsTrigger>
            </TabsList>

            {/* General Tab */}
            <TabsContent value="general" className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="name">Brand Kit Name</Label>
                <Input
                  id="name"
                  value={formData.name}
                  onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                  placeholder="Enter brand kit name"
                  required
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="description">Description</Label>
                <Textarea
                  id="description"
                  value={formData.description}
                  onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
                  placeholder="Describe your brand kit..."
                  rows={3}
                />
              </div>

              <div className="flex items-center space-x-2">
                <Switch
                  id="isDefault"
                  checked={formData.isDefault}
                  onCheckedChange={(checked) => setFormData(prev => ({ ...prev, isDefault: checked }))}
                />
                <Label htmlFor="isDefault">Set as default brand kit</Label>
              </div>

              <div className="flex items-center space-x-2">
                <Switch
                  id="isPublic"
                  checked={formData.isPublic}
                  onCheckedChange={(checked) => setFormData(prev => ({ ...prev, isPublic: checked }))}
                />
                <Label htmlFor="isPublic">Make this brand kit public</Label>
              </div>
            </TabsContent>

            {/* Colors Tab */}
            <TabsContent value="colors" className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Primary Color</Label>
                  <ColorPicker
                    value={formData.colors.primary}
                    onChange={(color) => handleColorChange('primary', color)}
                  />
                </div>
                <div className="space-y-2">
                  <Label>Secondary Color</Label>
                  <ColorPicker
                    value={formData.colors.secondary}
                    onChange={(color) => handleColorChange('secondary', color)}
                  />
                </div>
                <div className="space-y-2">
                  <Label>Accent Color</Label>
                  <ColorPicker
                    value={formData.colors.accent}
                    onChange={(color) => handleColorChange('accent', color)}
                  />
                </div>
                <div className="space-y-2">
                  <Label>Background Color</Label>
                  <ColorPicker
                    value={formData.colors.background}
                    onChange={(color) => handleColorChange('background', color)}
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label>Color Palette</Label>
                <div className="flex flex-wrap gap-2 mb-2">
                  {formData.colors.palette.map((color, index) => (
                    <div key={index} className="relative group">
                      <div
                        className="w-10 h-10 rounded border-2 border-gray-200 cursor-pointer"
                        style={{ backgroundColor: color }}
                      />
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="absolute -top-1 -right-1 h-5 w-5 p-0 bg-red-500 text-white rounded-full opacity-0 group-hover:opacity-100"
                        onClick={() => removeColorFromPalette(index)}
                      >
                        <X className="h-3 w-3" />
                      </Button>
                    </div>
                  ))}
                </div>
                <ColorPicker
                  value="#000000"
                  onChange={(color) => addColorToPalette(color)}
                />
              </div>
            </TabsContent>

            {/* Typography Tab */}
            <TabsContent value="typography" className="space-y-4">
              <div className="space-y-4">
                <div className="space-y-2">
                  <Label>Primary Font</Label>
                  <Select
                    value={formData.fonts.primary.family}
                    onValueChange={(value) => setFormData(prev => ({
                      ...prev,
                      fonts: {
                        ...prev.fonts,
                        primary: { ...prev.fonts.primary, family: value }
                      }
                    }))}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="Inter">Inter</SelectItem>
                      <SelectItem value="Arial">Arial</SelectItem>
                      <SelectItem value="Helvetica">Helvetica</SelectItem>
                      <SelectItem value="Times New Roman">Times New Roman</SelectItem>
                      <SelectItem value="Georgia">Georgia</SelectItem>
                      <SelectItem value="Verdana">Verdana</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label>Secondary Font</Label>
                  <Select
                    value={formData.fonts.secondary.family}
                    onValueChange={(value) => setFormData(prev => ({
                      ...prev,
                      fonts: {
                        ...prev.fonts,
                        secondary: { ...prev.fonts.secondary, family: value }
                      }
                    }))}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="Inter">Inter</SelectItem>
                      <SelectItem value="Arial">Arial</SelectItem>
                      <SelectItem value="Helvetica">Helvetica</SelectItem>
                      <SelectItem value="Times New Roman">Times New Roman</SelectItem>
                      <SelectItem value="Georgia">Georgia</SelectItem>
                      <SelectItem value="Verdana">Verdana</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label>Heading Font</Label>
                  <Select
                    value={formData.fonts.heading.family}
                    onValueChange={(value) => setFormData(prev => ({
                      ...prev,
                      fonts: {
                        ...prev.fonts,
                        heading: { ...prev.fonts.heading, family: value }
                      }
                    }))}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="Inter">Inter</SelectItem>
                      <SelectItem value="Arial">Arial</SelectItem>
                      <SelectItem value="Helvetica">Helvetica</SelectItem>
                      <SelectItem value="Times New Roman">Times New Roman</SelectItem>
                      <SelectItem value="Georgia">Georgia</SelectItem>
                      <SelectItem value="Verdana">Verdana</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </TabsContent>

            {/* Assets Tab */}
            <TabsContent value="assets" className="space-y-4">
              <div className="space-y-4">
                <div className="space-y-2">
                  <Label>Primary Logo</Label>
                  <input
                    type="file"
                    accept="image/*"
                    onChange={(e) => {
                      const file = e.target.files?.[0]
                      if (file) {
                        setFormData(prev => ({
                          ...prev,
                          logos: { ...prev.logos, primary: file }
                        }))
                      }
                    }}
                    className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
                  />
                </div>

                <div className="space-y-2">
                  <Label>Icon/Symbol</Label>
                  <input
                    type="file"
                    accept="image/*"
                    onChange={(e) => {
                      const file = e.target.files?.[0]
                      if (file) {
                        setFormData(prev => ({
                          ...prev,
                          logos: { ...prev.logos, icon: file }
                        }))
                      }
                    }}
                    className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
                  />
                </div>
              </div>
            </TabsContent>
          </Tabs>

          <DialogFooter className="mt-6">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={createBrandKitMutation.isLoading}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={!formData.name || createBrandKitMutation.isLoading}
            >
              {createBrandKitMutation.isLoading ? 'Creating...' : 'Create Brand Kit'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}