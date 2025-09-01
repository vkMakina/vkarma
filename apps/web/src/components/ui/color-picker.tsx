'use client'

import React, { useState, useRef, useEffect } from 'react'
import { HexColorPicker } from 'react-colorful'
import { Button } from './button'
import { Input } from './input'
import { Popover, PopoverContent, PopoverTrigger } from './popover'

interface ColorPickerProps {
  value: string
  onChange: (color: string) => void
  disabled?: boolean
  presetColors?: string[]
}

const defaultPresets = [
  '#000000', '#FFFFFF', '#FF0000', '#00FF00', '#0000FF',
  '#FFFF00', '#FF00FF', '#00FFFF', '#FFA500', '#800080',
  '#FFC0CB', '#A52A2A', '#808080', '#90EE90', '#FFB6C1'
]

export function ColorPicker({ 
  value, 
  onChange, 
  disabled = false,
  presetColors = defaultPresets 
}: ColorPickerProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [localValue, setLocalValue] = useState(value)

  useEffect(() => {
    setLocalValue(value)
  }, [value])

  const handleColorChange = (color: string) => {
    setLocalValue(color)
    onChange(color)
  }

  const handleHexChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const hex = e.target.value
    if (/^#[0-9A-F]{6}$/i.test(hex)) {
      handleColorChange(hex)
    }
    setLocalValue(hex)
  }

  return (
    <Popover open={isOpen} onOpenChange={setIsOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          disabled={disabled}
          className="w-full justify-start text-left font-normal"
        >
          <div className="flex items-center space-x-2">
            <div
              className="h-4 w-4 rounded border border-gray-300"
              style={{ backgroundColor: value }}
            />
            <span className="flex-1">{value.toUpperCase()}</span>
          </div>
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-64" align="start">
        <div className="space-y-3">
          {/* Color Picker */}
          <HexColorPicker color={value} onChange={handleColorChange} />
          
          {/* Hex Input */}
          <div className="flex items-center space-x-2">
            <Input
              value={localValue}
              onChange={handleHexChange}
              placeholder="#000000"
              className="font-mono text-sm"
            />
            <div
              className="h-8 w-8 rounded border border-gray-300 flex-shrink-0"
              style={{ backgroundColor: value }}
            />
          </div>
          
          {/* Preset Colors */}
          <div>
            <div className="text-sm font-medium mb-2">Presets</div>
            <div className="grid grid-cols-5 gap-2">
              {presetColors.map((color) => (
                <button
                  key={color}
                  className="h-8 w-8 rounded border border-gray-300 hover:scale-110 transition-transform"
                  style={{ backgroundColor: color }}
                  onClick={() => handleColorChange(color)}
                  title={color}
                />
              ))}
            </div>
          </div>
        </div>
      </PopoverContent>
    </Popover>
  )
}