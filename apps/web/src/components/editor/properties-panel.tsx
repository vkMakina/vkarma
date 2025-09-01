'use client'

import React, { useState, useEffect } from 'react'
import { fabric } from 'fabric'
import { 
  Type, 
  Palette, 
  Move, 
  RotateCw, 
  Layers,
  AlignLeft,
  AlignCenter,
  AlignRight,
  Bold,
  Italic,
  Underline
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Slider } from '@/components/ui/slider'
import { Separator } from '@/components/ui/separator'
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue 
} from '@/components/ui/select'
import { ScrollArea } from '@/components/ui/scroll-area'
import { ColorPicker } from '@/components/ui/color-picker'

interface PropertiesPanelProps {
  selectedObject: fabric.Object | null
  canvas: fabric.Canvas | null
  onUpdate: () => void
  readOnly?: boolean
}

export function PropertiesPanel({
  selectedObject,
  canvas,
  onUpdate,
  readOnly = false
}: PropertiesPanelProps) {
  const [properties, setProperties] = useState<any>({})

  useEffect(() => {
    if (selectedObject) {
      // Extract properties from selected object
      const props = {
        left: selectedObject.left || 0,
        top: selectedObject.top || 0,
        width: selectedObject.getScaledWidth() || 0,
        height: selectedObject.getScaledHeight() || 0,
        scaleX: selectedObject.scaleX || 1,
        scaleY: selectedObject.scaleY || 1,
        angle: selectedObject.angle || 0,
        opacity: (selectedObject.opacity || 1) * 100,
        fill: selectedObject.fill || '#000000',
        stroke: selectedObject.stroke || '',
        strokeWidth: selectedObject.strokeWidth || 0,
        // Text-specific properties
        text: (selectedObject as any).text || '',
        fontSize: (selectedObject as any).fontSize || 16,
        fontFamily: (selectedObject as any).fontFamily || 'Arial',
        fontWeight: (selectedObject as any).fontWeight || 'normal',
        fontStyle: (selectedObject as any).fontStyle || 'normal',
        textDecoration: (selectedObject as any).textDecoration || '',
        textAlign: (selectedObject as any).textAlign || 'left'
      }
      setProperties(props)
    } else {
      setProperties({})
    }
  }, [selectedObject])

  const updateProperty = (key: string, value: any) => {
    if (!selectedObject || readOnly) return

    const updates: any = { [key]: value }

    // Handle special cases
    if (key === 'opacity') {
      updates.opacity = value / 100
    }

    selectedObject.set(updates)
    canvas?.renderAll()
    onUpdate()
    
    setProperties(prev => ({ ...prev, [key]: value }))
  }

  const updateTextStyle = (style: 'bold' | 'italic' | 'underline') => {
    if (!selectedObject || readOnly || selectedObject.type !== 'textbox') return

    const textObj = selectedObject as fabric.Textbox

    switch (style) {
      case 'bold':
        const newWeight = textObj.fontWeight === 'bold' ? 'normal' : 'bold'
        updateProperty('fontWeight', newWeight)
        break
      case 'italic':
        const newStyle = textObj.fontStyle === 'italic' ? 'normal' : 'italic'
        updateProperty('fontStyle', newStyle)
        break
      case 'underline':
        const newDecoration = textObj.textDecoration === 'underline' ? '' : 'underline'
        updateProperty('textDecoration', newDecoration)
        break
    }
  }

  const updateAlignment = (align: 'left' | 'center' | 'right') => {
    updateProperty('textAlign', align)
  }

  if (!selectedObject) {
    return (
      <div className="p-4">
        <div className="text-center text-gray-500">
          <Layers className="h-8 w-8 mx-auto mb-2 text-gray-400" />
          <div className="text-sm">Select an object to edit properties</div>
        </div>
      </div>
    )
  }

  return (
    <ScrollArea className="h-full">
      <div className="p-4 space-y-6">
        {/* Object Type */}
        <div>
          <Label className="text-sm font-semibold text-gray-700">
            {selectedObject.type?.charAt(0).toUpperCase() + selectedObject.type?.slice(1)} Properties
          </Label>
        </div>

        {/* Position & Size */}
        <div className="space-y-4">
          <h3 className="text-sm font-medium text-gray-800">Position & Size</h3>
          
          <div className="grid grid-cols-2 gap-2">
            <div>
              <Label className="text-xs text-gray-600">X</Label>
              <Input
                type="number"
                value={Math.round(properties.left || 0)}
                onChange={(e) => updateProperty('left', parseFloat(e.target.value) || 0)}
                disabled={readOnly}
                className="h-8"
              />
            </div>
            <div>
              <Label className="text-xs text-gray-600">Y</Label>
              <Input
                type="number"
                value={Math.round(properties.top || 0)}
                onChange={(e) => updateProperty('top', parseFloat(e.target.value) || 0)}
                disabled={readOnly}
                className="h-8"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <Label className="text-xs text-gray-600">Width</Label>
              <Input
                type="number"
                value={Math.round(properties.width || 0)}
                onChange={(e) => {
                  const newWidth = parseFloat(e.target.value) || 0
                  const currentWidth = selectedObject.getScaledWidth()
                  const scaleX = currentWidth > 0 ? newWidth / currentWidth : 1
                  updateProperty('scaleX', scaleX)
                }}
                disabled={readOnly}
                className="h-8"
              />
            </div>
            <div>
              <Label className="text-xs text-gray-600">Height</Label>
              <Input
                type="number"
                value={Math.round(properties.height || 0)}
                onChange={(e) => {
                  const newHeight = parseFloat(e.target.value) || 0
                  const currentHeight = selectedObject.getScaledHeight()
                  const scaleY = currentHeight > 0 ? newHeight / currentHeight : 1
                  updateProperty('scaleY', scaleY)
                }}
                disabled={readOnly}
                className="h-8"
              />
            </div>
          </div>

          <div>
            <Label className="text-xs text-gray-600">Rotation</Label>
            <div className="flex items-center space-x-2">
              <Slider
                value={[properties.angle || 0]}
                onValueChange={([value]) => updateProperty('angle', value)}
                min={-180}
                max={180}
                step={1}
                disabled={readOnly}
                className="flex-1"
              />
              <Input
                type="number"
                value={Math.round(properties.angle || 0)}
                onChange={(e) => updateProperty('angle', parseFloat(e.target.value) || 0)}
                disabled={readOnly}
                className="h-8 w-16"
              />
            </div>
          </div>
        </div>

        <Separator />

        {/* Appearance */}
        <div className="space-y-4">
          <h3 className="text-sm font-medium text-gray-800">Appearance</h3>

          <div>
            <Label className="text-xs text-gray-600">Opacity</Label>
            <div className="flex items-center space-x-2">
              <Slider
                value={[properties.opacity || 100]}
                onValueChange={([value]) => updateProperty('opacity', value)}
                min={0}
                max={100}
                step={1}
                disabled={readOnly}
                className="flex-1"
              />
              <span className="text-xs text-gray-600 w-8">
                {Math.round(properties.opacity || 100)}%
              </span>
            </div>
          </div>

          <div>
            <Label className="text-xs text-gray-600">Fill Color</Label>
            <ColorPicker
              value={properties.fill || '#000000'}
              onChange={(color) => updateProperty('fill', color)}
              disabled={readOnly}
            />
          </div>

          <div>
            <Label className="text-xs text-gray-600">Stroke Color</Label>
            <ColorPicker
              value={properties.stroke || '#000000'}
              onChange={(color) => updateProperty('stroke', color)}
              disabled={readOnly}
            />
          </div>

          <div>
            <Label className="text-xs text-gray-600">Stroke Width</Label>
            <Input
              type="number"
              value={properties.strokeWidth || 0}
              onChange={(e) => updateProperty('strokeWidth', parseFloat(e.target.value) || 0)}
              min={0}
              disabled={readOnly}
              className="h-8"
            />
          </div>
        </div>

        {/* Text Properties */}
        {selectedObject.type === 'textbox' && (
          <>
            <Separator />
            <div className="space-y-4">
              <h3 className="text-sm font-medium text-gray-800">Text</h3>

              <div>
                <Label className="text-xs text-gray-600">Content</Label>
                <textarea
                  value={properties.text || ''}
                  onChange={(e) => updateProperty('text', e.target.value)}
                  disabled={readOnly}
                  className="w-full h-20 px-3 py-2 text-sm border border-gray-300 rounded-md resize-none focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="Enter text content..."
                />
              </div>

              <div>
                <Label className="text-xs text-gray-600">Font Family</Label>
                <Select
                  value={properties.fontFamily || 'Arial'}
                  onValueChange={(value) => updateProperty('fontFamily', value)}
                  disabled={readOnly}
                >
                  <SelectTrigger className="h-8">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="Arial">Arial</SelectItem>
                    <SelectItem value="Helvetica">Helvetica</SelectItem>
                    <SelectItem value="Times New Roman">Times New Roman</SelectItem>
                    <SelectItem value="Georgia">Georgia</SelectItem>
                    <SelectItem value="Verdana">Verdana</SelectItem>
                    <SelectItem value="Courier New">Courier New</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label className="text-xs text-gray-600">Font Size</Label>
                <Input
                  type="number"
                  value={properties.fontSize || 16}
                  onChange={(e) => updateProperty('fontSize', parseFloat(e.target.value) || 16)}
                  min={8}
                  max={144}
                  disabled={readOnly}
                  className="h-8"
                />
              </div>

              {/* Text Style Buttons */}
              <div>
                <Label className="text-xs text-gray-600">Style</Label>
                <div className="flex items-center space-x-1 mt-1">
                  <Button
                    variant={properties.fontWeight === 'bold' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => updateTextStyle('bold')}
                    disabled={readOnly}
                    className="h-8 w-8 p-0"
                  >
                    <Bold className="h-4 w-4" />
                  </Button>
                  <Button
                    variant={properties.fontStyle === 'italic' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => updateTextStyle('italic')}
                    disabled={readOnly}
                    className="h-8 w-8 p-0"
                  >
                    <Italic className="h-4 w-4" />
                  </Button>
                  <Button
                    variant={properties.textDecoration === 'underline' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => updateTextStyle('underline')}
                    disabled={readOnly}
                    className="h-8 w-8 p-0"
                  >
                    <Underline className="h-4 w-4" />
                  </Button>
                </div>
              </div>

              {/* Text Alignment */}
              <div>
                <Label className="text-xs text-gray-600">Alignment</Label>
                <div className="flex items-center space-x-1 mt-1">
                  <Button
                    variant={properties.textAlign === 'left' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => updateAlignment('left')}
                    disabled={readOnly}
                    className="h-8 w-8 p-0"
                  >
                    <AlignLeft className="h-4 w-4" />
                  </Button>
                  <Button
                    variant={properties.textAlign === 'center' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => updateAlignment('center')}
                    disabled={readOnly}
                    className="h-8 w-8 p-0"
                  >
                    <AlignCenter className="h-4 w-4" />
                  </Button>
                  <Button
                    variant={properties.textAlign === 'right' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => updateAlignment('right')}
                    disabled={readOnly}
                    className="h-8 w-8 p-0"
                  >
                    <AlignRight className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            </div>
          </>
        )}
      </div>
    </ScrollArea>
  )
}