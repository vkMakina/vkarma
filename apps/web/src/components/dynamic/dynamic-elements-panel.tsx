'use client'

import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import { 
  Plus, 
  Edit, 
  Trash2, 
  RefreshCw, 
  Database, 
  Clock, 
  Globe,
  BarChart3,
  TrendingUp,
  Calendar,
  MapPin,
  DollarSign,
  Users,
  Activity
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue 
} from '@/components/ui/select'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { CreateDynamicElementDialog } from './create-dynamic-element-dialog'
import { DynamicElementPreview } from './dynamic-element-preview'
import { tracking } from '@/lib/observability'

interface DynamicElement {
  id: string
  name: string
  type: 'chart' | 'table' | 'metric' | 'text' | 'image' | 'map'
  dataSource: {
    type: 'api' | 'database' | 'file' | 'realtime'
    endpoint?: string
    query?: string
    refreshInterval: number
    headers?: Record<string, string>
  }
  configuration: {
    chartType?: 'line' | 'bar' | 'pie' | 'doughnut' | 'area'
    columns?: string[]
    formatting?: Record<string, any>
    filters?: any[]
    aggregation?: string
  }
  styling: {
    width: number
    height: number
    backgroundColor?: string
    textColor?: string
    fontSize?: number
    fontFamily?: string
  }
  isActive: boolean
  lastUpdated: string
  createdAt: string
}

const ELEMENT_TYPES = [
  { 
    value: 'chart', 
    label: 'Chart', 
    icon: BarChart3,
    description: 'Interactive charts and graphs'
  },
  { 
    value: 'table', 
    label: 'Data Table', 
    icon: Database,
    description: 'Dynamic data tables'
  },
  { 
    value: 'metric', 
    label: 'Metric', 
    icon: TrendingUp,
    description: 'Key performance indicators'
  },
  { 
    value: 'text', 
    label: 'Dynamic Text', 
    icon: Activity,
    description: 'Text with live data'
  },
  { 
    value: 'map', 
    label: 'Map', 
    icon: MapPin,
    description: 'Interactive maps'
  }
]

interface DynamicElementsPanelProps {
  presentationId: string
  slideId?: string
  onElementSelect?: (element: DynamicElement) => void
}

export function DynamicElementsPanel({ 
  presentationId, 
  slideId,
  onElementSelect 
}: DynamicElementsPanelProps) {
  const queryClient = useQueryClient()
  const [showCreateDialog, setShowCreateDialog] = useState(false)
  const [selectedType, setSelectedType] = useState<string>('all')
  const [searchQuery, setSearchQuery] = useState('')

  // Load dynamic elements
  const { data: elements = [], isLoading, error } = useQuery(
    ['dynamic-elements', presentationId],
    async () => {
      const response = await fetch(`/api/presentations/${presentationId}/dynamic-elements`)
      if (!response.ok) {
        throw new Error('Failed to load dynamic elements')
      }
      return response.json()
    }
  )

  // Delete element mutation
  const deleteElementMutation = useMutation(
    async (elementId: string) => {
      const response = await fetch(`/api/dynamic-elements/${elementId}`, {
        method: 'DELETE'
      })
      if (!response.ok) {
        throw new Error('Failed to delete element')
      }
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['dynamic-elements', presentationId])
      }
    }
  )

  // Refresh element data mutation
  const refreshElementMutation = useMutation(
    async (elementId: string) => {
      const response = await fetch(`/api/dynamic-elements/${elementId}/refresh`, {
        method: 'POST'
      })
      if (!response.ok) {
        throw new Error('Failed to refresh element')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['dynamic-elements', presentationId])
      }
    }
  )

  // Toggle element active state
  const toggleElementMutation = useMutation(
    async ({ elementId, isActive }: { elementId: string; isActive: boolean }) => {
      const response = await fetch(`/api/dynamic-elements/${elementId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ isActive })
      })
      if (!response.ok) {
        throw new Error('Failed to update element')
      }
      return response.json()
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['dynamic-elements', presentationId])
      }
    }
  )

  const filteredElements = elements.filter((element: DynamicElement) => {
    const matchesType = selectedType === 'all' || element.type === selectedType
    const matchesSearch = !searchQuery || 
      element.name.toLowerCase().includes(searchQuery.toLowerCase())
    return matchesType && matchesSearch
  })

  const handleElementAction = (action: string, element: DynamicElement) => {
    switch (action) {
      case 'select':
        if (onElementSelect) {
          onElementSelect(element)
          tracking.trackUserAction('dynamic_element_selected', {
            element_id: element.id,
            element_type: element.type,
            presentation_id: presentationId
          })
        }
        break
      case 'edit':
        window.open(`/dynamic-elements/${element.id}/edit`, '_blank')
        tracking.trackUserAction('dynamic_element_edit_started', {
          element_id: element.id,
          element_type: element.type
        })
        break
      case 'refresh':
        refreshElementMutation.mutate(element.id)
        tracking.trackUserAction('dynamic_element_refreshed', {
          element_id: element.id,
          element_type: element.type
        })
        break
      case 'toggle':
        toggleElementMutation.mutate({
          elementId: element.id,
          isActive: !element.isActive
        })
        tracking.trackUserAction('dynamic_element_toggled', {
          element_id: element.id,
          new_state: !element.isActive
        })
        break
      case 'delete':
        if (confirm('Are you sure you want to delete this dynamic element?')) {
          deleteElementMutation.mutate(element.id)
          tracking.trackUserAction('dynamic_element_deleted', {
            element_id: element.id,
            element_type: element.type
          })
        }
        break
    }
  }

  const getElementIcon = (type: string) => {
    const elementType = ELEMENT_TYPES.find(t => t.value === type)
    return elementType?.icon || Activity
  }

  const getRefreshIntervalLabel = (interval: number) => {
    if (interval < 60) return `${interval}s`
    if (interval < 3600) return `${Math.floor(interval / 60)}m`
    return `${Math.floor(interval / 3600)}h`
  }

  const DynamicElementCard = ({ element }: { element: DynamicElement }) => {
    const Icon = getElementIcon(element.type)
    
    return (
      <Card className={`group hover:shadow-lg transition-shadow ${!element.isActive ? 'opacity-60' : ''}`}>
        <CardHeader className="pb-3">
          <div className="flex items-start justify-between">
            <div className="flex items-start space-x-3">
              <div className={`p-2 rounded-lg ${element.isActive ? 'bg-blue-100 text-blue-600' : 'bg-gray-100 text-gray-400'}`}>
                <Icon className="h-5 w-5" />
              </div>
              <div>
                <CardTitle className="text-base flex items-center space-x-2">
                  <span>{element.name}</span>
                  {!element.isActive && (
                    <Badge variant="secondary" className="text-xs">
                      Disabled
                    </Badge>
                  )}
                </CardTitle>
                <div className="flex items-center space-x-2 text-sm text-gray-600 mt-1">
                  <Badge variant="outline" className="text-xs">
                    {element.type}
                  </Badge>
                  <span>•</span>
                  <Clock className="h-3 w-3" />
                  <span>{getRefreshIntervalLabel(element.dataSource.refreshInterval)}</span>
                </div>
              </div>
            </div>

            <div className="flex items-center space-x-1">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => handleElementAction('refresh', element)}
                disabled={refreshElementMutation.isLoading}
                className="h-8 w-8 p-0"
                title="Refresh data"
              >
                <RefreshCw className={`h-4 w-4 ${refreshElementMutation.isLoading ? 'animate-spin' : ''}`} />
              </Button>
              
              <Button
                variant="ghost"
                size="sm"
                onClick={() => handleElementAction('toggle', element)}
                className="h-8 w-8 p-0"
                title={element.isActive ? 'Disable' : 'Enable'}
              >
                <Activity className={`h-4 w-4 ${element.isActive ? 'text-green-600' : 'text-gray-400'}`} />
              </Button>
            </div>
          </div>
        </CardHeader>

        <CardContent className="space-y-3">
          {/* Data Source Info */}
          <div className="text-sm">
            <div className="flex items-center space-x-2 text-gray-600">
              <Database className="h-4 w-4" />
              <span className="capitalize">{element.dataSource.type}</span>
              {element.dataSource.endpoint && (
                <>
                  <span>•</span>
                  <span className="truncate max-w-32" title={element.dataSource.endpoint}>
                    {element.dataSource.endpoint}
                  </span>
                </>
              )}
            </div>
          </div>

          {/* Preview */}
          <div className="border rounded-lg p-3 bg-gray-50">
            <DynamicElementPreview element={element} compact />
          </div>

          {/* Last Updated */}
          <div className="text-xs text-gray-500">
            Updated: {new Date(element.lastUpdated).toLocaleString()}
          </div>

          {/* Actions */}
          <div className="flex space-x-2 pt-2">
            {onElementSelect && (
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleElementAction('select', element)}
                className="flex-1"
              >
                <Plus className="h-4 w-4 mr-1" />
                Add to Slide
              </Button>
            )}
            
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleElementAction('edit', element)}
              className="flex-1"
            >
              <Edit className="h-4 w-4 mr-1" />
              Edit
            </Button>
            
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleElementAction('delete', element)}
              className="text-red-600 hover:text-red-700"
            >
              <Trash2 className="h-4 w-4" />
            </Button>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="p-4 border-b border-gray-200">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-lg font-semibold">Dynamic Elements</h3>
            <p className="text-sm text-gray-600">
              Add live data elements to your presentation
            </p>
          </div>
          
          <Button 
            size="sm"
            onClick={() => setShowCreateDialog(true)}
          >
            <Plus className="h-4 w-4 mr-1" />
            Create
          </Button>
        </div>

        {/* Filters */}
        <div className="space-y-3">
          <Input
            placeholder="Search elements..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full"
          />
          
          <Select value={selectedType} onValueChange={setSelectedType}>
            <SelectTrigger>
              <SelectValue placeholder="Filter by type" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Types</SelectItem>
              {ELEMENT_TYPES.map((type) => (
                <SelectItem key={type.value} value={type.value}>
                  {type.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-4">
        {isLoading ? (
          <div className="space-y-4">
            {Array.from({ length: 3 }).map((_, i) => (
              <Card key={i} className="animate-pulse">
                <CardHeader>
                  <div className="flex items-center space-x-3">
                    <div className="w-10 h-10 bg-gray-200 rounded-lg" />
                    <div className="space-y-2">
                      <div className="h-4 bg-gray-200 rounded w-24" />
                      <div className="h-3 bg-gray-200 rounded w-16" />
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="h-20 bg-gray-200 rounded mb-3" />
                  <div className="flex space-x-2">
                    <div className="h-8 bg-gray-200 rounded flex-1" />
                    <div className="h-8 bg-gray-200 rounded flex-1" />
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        ) : error ? (
          <div className="text-center py-8">
            <div className="text-red-600 mb-2">Failed to load dynamic elements</div>
            <Button onClick={() => window.location.reload()}>
              Try Again
            </Button>
          </div>
        ) : filteredElements.length === 0 ? (
          <div className="text-center py-8">
            <Activity className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <div className="text-gray-500 mb-4">
              {elements.length === 0 ? 'No dynamic elements found' : 'No elements match your filters'}
            </div>
            <Button onClick={() => setShowCreateDialog(true)}>
              <Plus className="h-4 w-4 mr-2" />
              Create Dynamic Element
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            {filteredElements.map((element) => (
              <DynamicElementCard key={element.id} element={element} />
            ))}
          </div>
        )}
      </div>

      {/* Create Dialog */}
      <CreateDynamicElementDialog
        open={showCreateDialog}
        onOpenChange={setShowCreateDialog}
        presentationId={presentationId}
        onSuccess={() => {
          queryClient.invalidateQueries(['dynamic-elements', presentationId])
        }}
      />
    </div>
  )
}