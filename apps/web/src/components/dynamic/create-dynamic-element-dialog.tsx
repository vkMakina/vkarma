'use client'

import React, { useState } from 'react'
import { useMutation } from 'react-query'
import { 
  Database, 
  Globe, 
  FileText, 
  Activity,
  Settings,
  Palette
} from 'lucide-react'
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
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Switch } from '@/components/ui/switch'
import { ColorPicker } from '@/components/ui/color-picker'
import { tracking } from '@/lib/observability'

interface CreateDynamicElementDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  presentationId: string
  onSuccess: () => void
}

const ELEMENT_TYPES = [
  { 
    value: 'chart', 
    label: 'Chart', 
    description: 'Line, bar, pie charts with live data'
  },
  { 
    value: 'table', 
    label: 'Data Table', 
    description: 'Sortable tables with real-time updates'
  },
  { 
    value: 'metric', 
    label: 'Metric', 
    description: 'KPI displays with trend indicators'
  },
  { 
    value: 'text', 
    label: 'Dynamic Text', 
    description: 'Text content updated from data sources'
  },
  { 
    value: 'map', 
    label: 'Map', 
    description: 'Interactive maps with location data'
  }
]

const DATA_SOURCE_TYPES = [
  { value: 'api', label: 'REST API', icon: Globe },
  { value: 'database', label: 'Database Query', icon: Database },
  { value: 'file', label: 'File Upload', icon: FileText },
  { value: 'realtime', label: 'Real-time Stream', icon: Activity }
]

const CHART_TYPES = [
  { value: 'line', label: 'Line Chart' },
  { value: 'bar', label: 'Bar Chart' },
  { value: 'pie', label: 'Pie Chart' },
  { value: 'doughnut', label: 'Doughnut Chart' },
  { value: 'area', label: 'Area Chart' }
]

export function CreateDynamicElementDialog({
  open,
  onOpenChange,
  presentationId,
  onSuccess
}: CreateDynamicElementDialogProps) {
  const [formData, setFormData] = useState({
    name: '',
    type: '',
    dataSource: {
      type: '',
      endpoint: '',
      query: '',
      refreshInterval: 300, // 5 minutes
      headers: {} as Record<string, string>
    },
    configuration: {
      chartType: 'line',
      columns: [] as string[],
      formatting: {},
      filters: [],
      aggregation: 'none'
    },
    styling: {
      width: 400,
      height: 300,
      backgroundColor: '#ffffff',
      textColor: '#000000',
      fontSize: 14,
      fontFamily: 'Arial'
    },
    isActive: true
  })

  const [headerKey, setHeaderKey] = useState('')
  const [headerValue, setHeaderValue] = useState('')

  const createElementMutation = useMutation(
    async (data: any) => {
      const response = await fetch(`/api/presentations/${presentationId}/dynamic-elements`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      })
      if (!response.ok) {
        throw new Error('Failed to create dynamic element')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        onSuccess()
        onOpenChange(false)
        resetForm()
        tracking.trackUserAction('dynamic_element_created', {
          element_type: formData.type,
          data_source_type: formData.dataSource.type,
          presentation_id: presentationId
        })
      }
    }
  )

  const resetForm = () => {
    setFormData({
      name: '',
      type: '',
      dataSource: {
        type: '',
        endpoint: '',
        query: '',
        refreshInterval: 300,
        headers: {}
      },
      configuration: {
        chartType: 'line',
        columns: [],
        formatting: {},
        filters: [],
        aggregation: 'none'
      },
      styling: {
        width: 400,
        height: 300,
        backgroundColor: '#ffffff',
        textColor: '#000000',
        fontSize: 14,
        fontFamily: 'Arial'
      },
      isActive: true
    })
    setHeaderKey('')
    setHeaderValue('')
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    createElementMutation.mutate(formData)
  }

  const addHeader = () => {
    if (headerKey && headerValue) {
      setFormData(prev => ({
        ...prev,
        dataSource: {
          ...prev.dataSource,
          headers: {
            ...prev.dataSource.headers,
            [headerKey]: headerValue
          }
        }
      }))
      setHeaderKey('')
      setHeaderValue('')
    }
  }

  const removeHeader = (key: string) => {
    setFormData(prev => {
      const newHeaders = { ...prev.dataSource.headers }
      delete newHeaders[key]
      return {
        ...prev,
        dataSource: {
          ...prev.dataSource,
          headers: newHeaders
        }
      }
    })
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[600px] max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Create Dynamic Element</DialogTitle>
          <DialogDescription>
            Add a live data element that updates automatically in your presentation.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit}>
          <Tabs defaultValue="general" className="space-y-4">
            <TabsList className="grid w-full grid-cols-4">
              <TabsTrigger value="general">General</TabsTrigger>
              <TabsTrigger value="datasource">Data Source</TabsTrigger>
              <TabsTrigger value="configuration">Config</TabsTrigger>
              <TabsTrigger value="styling">Styling</TabsTrigger>
            </TabsList>

            {/* General Tab */}
            <TabsContent value="general" className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="name">Element Name</Label>
                <Input
                  id="name"
                  value={formData.name}
                  onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                  placeholder="Enter element name"
                  required
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="type">Element Type</Label>
                <Select
                  value={formData.type}
                  onValueChange={(value) => setFormData(prev => ({ ...prev, type: value }))}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select element type" />
                  </SelectTrigger>
                  <SelectContent>
                    {ELEMENT_TYPES.map((type) => (
                      <SelectItem key={type.value} value={type.value}>
                        <div>
                          <div className="font-medium">{type.label}</div>
                          <div className="text-xs text-gray-600">{type.description}</div>
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="flex items-center space-x-2">
                <Switch
                  id="isActive"
                  checked={formData.isActive}
                  onCheckedChange={(checked) => setFormData(prev => ({ ...prev, isActive: checked }))}
                />
                <Label htmlFor="isActive">Enable element</Label>
              </div>
            </TabsContent>

            {/* Data Source Tab */}
            <TabsContent value="datasource" className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="dataSourceType">Data Source Type</Label>
                <Select
                  value={formData.dataSource.type}
                  onValueChange={(value) => setFormData(prev => ({
                    ...prev,
                    dataSource: { ...prev.dataSource, type: value }
                  }))}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select data source" />
                  </SelectTrigger>
                  <SelectContent>
                    {DATA_SOURCE_TYPES.map((type) => (
                      <SelectItem key={type.value} value={type.value}>
                        <div className="flex items-center space-x-2">
                          <type.icon className="h-4 w-4" />
                          <span>{type.label}</span>
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {formData.dataSource.type === 'api' && (
                <>
                  <div className="space-y-2">
                    <Label htmlFor="endpoint">API Endpoint</Label>
                    <Input
                      id="endpoint"
                      value={formData.dataSource.endpoint}
                      onChange={(e) => setFormData(prev => ({
                        ...prev,
                        dataSource: { ...prev.dataSource, endpoint: e.target.value }
                      }))}
                      placeholder="https://api.example.com/data"
                    />
                  </div>

                  {/* Headers */}
                  <div className="space-y-2">
                    <Label>Headers</Label>
                    <div className="space-y-2">
                      {Object.entries(formData.dataSource.headers).map(([key, value]) => (
                        <div key={key} className="flex items-center space-x-2">
                          <Input value={key} disabled className="flex-1" />
                          <Input value={value} disabled className="flex-1" />
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => removeHeader(key)}
                          >
                            Remove
                          </Button>
                        </div>
                      ))}
                      
                      <div className="flex items-center space-x-2">
                        <Input
                          placeholder="Header name"
                          value={headerKey}
                          onChange={(e) => setHeaderKey(e.target.value)}
                          className="flex-1"
                        />
                        <Input
                          placeholder="Header value"
                          value={headerValue}
                          onChange={(e) => setHeaderValue(e.target.value)}
                          className="flex-1"
                        />
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={addHeader}
                        >
                          Add
                        </Button>
                      </div>
                    </div>
                  </div>
                </>
              )}

              {formData.dataSource.type === 'database' && (
                <div className="space-y-2">
                  <Label htmlFor="query">SQL Query</Label>
                  <Textarea
                    id="query"
                    value={formData.dataSource.query}
                    onChange={(e) => setFormData(prev => ({
                      ...prev,
                      dataSource: { ...prev.dataSource, query: e.target.value }
                    }))}
                    placeholder="SELECT * FROM table_name WHERE condition"
                    rows={4}
                  />
                </div>
              )}

              <div className="space-y-2">
                <Label htmlFor="refreshInterval">Refresh Interval (seconds)</Label>
                <Select
                  value={formData.dataSource.refreshInterval.toString()}
                  onValueChange={(value) => setFormData(prev => ({
                    ...prev,
                    dataSource: { ...prev.dataSource, refreshInterval: parseInt(value) }
                  }))}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="30">30 seconds</SelectItem>
                    <SelectItem value="60">1 minute</SelectItem>
                    <SelectItem value="300">5 minutes</SelectItem>
                    <SelectItem value="900">15 minutes</SelectItem>
                    <SelectItem value="1800">30 minutes</SelectItem>
                    <SelectItem value="3600">1 hour</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </TabsContent>

            {/* Configuration Tab */}
            <TabsContent value="configuration" className="space-y-4">
              {formData.type === 'chart' && (
                <div className="space-y-2">
                  <Label htmlFor="chartType">Chart Type</Label>
                  <Select
                    value={formData.configuration.chartType}
                    onValueChange={(value) => setFormData(prev => ({
                      ...prev,
                      configuration: { ...prev.configuration, chartType: value }
                    }))}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {CHART_TYPES.map((type) => (
                        <SelectItem key={type.value} value={type.value}>
                          {type.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              )}

              <div className="space-y-2">
                <Label htmlFor="aggregation">Data Aggregation</Label>
                <Select
                  value={formData.configuration.aggregation}
                  onValueChange={(value) => setFormData(prev => ({
                    ...prev,
                    configuration: { ...prev.configuration, aggregation: value }
                  }))}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">None</SelectItem>
                    <SelectItem value="sum">Sum</SelectItem>
                    <SelectItem value="average">Average</SelectItem>
                    <SelectItem value="count">Count</SelectItem>
                    <SelectItem value="min">Minimum</SelectItem>
                    <SelectItem value="max">Maximum</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </TabsContent>

            {/* Styling Tab */}
            <TabsContent value="styling" className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="width">Width (px)</Label>
                  <Input
                    id="width"
                    type="number"
                    value={formData.styling.width}
                    onChange={(e) => setFormData(prev => ({
                      ...prev,
                      styling: { ...prev.styling, width: parseInt(e.target.value) || 400 }
                    }))}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="height">Height (px)</Label>
                  <Input
                    id="height"
                    type="number"
                    value={formData.styling.height}
                    onChange={(e) => setFormData(prev => ({
                      ...prev,
                      styling: { ...prev.styling, height: parseInt(e.target.value) || 300 }
                    }))}
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="backgroundColor">Background Color</Label>
                <ColorPicker
                  value={formData.styling.backgroundColor || '#ffffff'}
                  onChange={(color) => setFormData(prev => ({
                    ...prev,
                    styling: { ...prev.styling, backgroundColor: color }
                  }))}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="textColor">Text Color</Label>
                <ColorPicker
                  value={formData.styling.textColor || '#000000'}
                  onChange={(color) => setFormData(prev => ({
                    ...prev,
                    styling: { ...prev.styling, textColor: color }
                  }))}
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="fontSize">Font Size</Label>
                  <Input
                    id="fontSize"
                    type="number"
                    value={formData.styling.fontSize}
                    onChange={(e) => setFormData(prev => ({
                      ...prev,
                      styling: { ...prev.styling, fontSize: parseInt(e.target.value) || 14 }
                    }))}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="fontFamily">Font Family</Label>
                  <Select
                    value={formData.styling.fontFamily}
                    onValueChange={(value) => setFormData(prev => ({
                      ...prev,
                      styling: { ...prev.styling, fontFamily: value }
                    }))}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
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
          </Tabs>

          <DialogFooter className="mt-6">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={createElementMutation.isLoading}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={!formData.name || !formData.type || !formData.dataSource.type || createElementMutation.isLoading}
            >
              {createElementMutation.isLoading ? 'Creating...' : 'Create Element'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}