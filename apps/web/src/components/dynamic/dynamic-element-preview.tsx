'use client'

import React, { useEffect, useState } from 'react'
import { Line, Bar, Pie, Doughnut } from 'react-chartjs-2'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  Filler
} from 'chart.js'
import { 
  TrendingUp, 
  TrendingDown, 
  Minus,
  Database,
  AlertCircle,
  RefreshCw
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'

// Register Chart.js components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  Filler
)

interface DynamicElement {
  id: string
  name: string
  type: 'chart' | 'table' | 'metric' | 'text' | 'image' | 'map'
  dataSource: {
    type: 'api' | 'database' | 'file' | 'realtime'
    endpoint?: string
    query?: string
    refreshInterval: number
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
}

interface DynamicElementPreviewProps {
  element: DynamicElement
  compact?: boolean
  data?: any
}

// Sample data for preview
const getSampleData = (element: DynamicElement) => {
  switch (element.type) {
    case 'chart':
      return {
        labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
        datasets: [{
          label: 'Sample Data',
          data: [12, 19, 3, 5, 2, 3],
          borderColor: 'rgb(75, 192, 192)',
          backgroundColor: 'rgba(75, 192, 192, 0.2)',
          tension: element.configuration.chartType === 'line' ? 0.1 : 0
        }]
      }
    case 'metric':
      return {
        value: 42.5,
        change: 15.3,
        trend: 'up',
        previousValue: 36.9
      }
    case 'table':
      return [
        { id: 1, name: 'Product A', sales: 1234, revenue: '$12,340' },
        { id: 2, name: 'Product B', sales: 987, revenue: '$9,870' },
        { id: 3, name: 'Product C', sales: 765, revenue: '$7,650' }
      ]
    case 'text':
      return {
        content: 'Live data will appear here',
        lastUpdate: new Date().toLocaleString()
      }
    default:
      return null
  }
}

export function DynamicElementPreview({ element, compact = false, data }: DynamicElementPreviewProps) {
  const [previewData, setPreviewData] = useState(data || getSampleData(element))
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (data) {
      setPreviewData(data)
    } else {
      setPreviewData(getSampleData(element))
    }
  }, [data, element])

  const renderChart = () => {
    if (!previewData || !previewData.labels) {
      return (
        <div className="flex items-center justify-center h-full text-gray-500">
          <AlertCircle className="h-6 w-6 mr-2" />
          No data available
        </div>
      )
    }

    const chartOptions = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: !compact,
          position: 'top' as const,
        },
        title: {
          display: !compact,
          text: element.name,
        },
      },
      scales: element.configuration.chartType !== 'pie' && element.configuration.chartType !== 'doughnut' ? {
        y: {
          display: !compact,
          beginAtZero: true,
        },
        x: {
          display: !compact,
        }
      } : undefined
    }

    switch (element.configuration.chartType) {
      case 'line':
        return <Line data={previewData} options={chartOptions} />
      case 'bar':
        return <Bar data={previewData} options={chartOptions} />
      case 'pie':
        return <Pie data={previewData} options={chartOptions} />
      case 'doughnut':
        return <Doughnut data={previewData} options={chartOptions} />
      case 'area':
        const areaData = {
          ...previewData,
          datasets: previewData.datasets.map((dataset: any) => ({
            ...dataset,
            fill: true
          }))
        }
        return <Line data={areaData} options={chartOptions} />
      default:
        return <Line data={previewData} options={chartOptions} />
    }
  }

  const renderMetric = () => {
    if (!previewData) return null

    const { value, change, trend, previousValue } = previewData
    const TrendIcon = trend === 'up' ? TrendingUp : trend === 'down' ? TrendingDown : Minus
    const trendColor = trend === 'up' ? 'text-green-600' : trend === 'down' ? 'text-red-600' : 'text-gray-600'

    return (
      <div className="flex flex-col items-center justify-center h-full p-4">
        <div className={`text-3xl font-bold ${compact ? 'text-xl' : ''}`} style={{ color: element.styling.textColor }}>
          {typeof value === 'number' ? value.toLocaleString() : value}
        </div>
        {!compact && (
          <div className="flex items-center space-x-1 mt-2">
            <TrendIcon className={`h-4 w-4 ${trendColor}`} />
            <span className={`text-sm ${trendColor}`}>
              {change > 0 ? '+' : ''}{change}%
            </span>
            <span className="text-sm text-gray-500">vs previous</span>
          </div>
        )}
      </div>
    )
  }

  const renderTable = () => {
    if (!Array.isArray(previewData)) return null

    return (
      <div className="overflow-auto h-full">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b">
              {Object.keys(previewData[0] || {}).map((key) => (
                <th key={key} className="text-left p-2 font-medium">
                  {key.charAt(0).toUpperCase() + key.slice(1)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {previewData.slice(0, compact ? 3 : 10).map((row, index) => (
              <tr key={index} className="border-b">
                {Object.values(row).map((value, cellIndex) => (
                  <td key={cellIndex} className="p-2">
                    {String(value)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {compact && previewData.length > 3 && (
          <div className="text-center text-xs text-gray-500 mt-2">
            +{previewData.length - 3} more rows
          </div>
        )}
      </div>
    )
  }

  const renderText = () => {
    if (!previewData) return null

    return (
      <div className="flex flex-col justify-center h-full p-4">
        <div 
          className={`${compact ? 'text-sm' : 'text-base'}`}
          style={{ 
            color: element.styling.textColor,
            fontSize: compact ? '12px' : `${element.styling.fontSize}px`,
            fontFamily: element.styling.fontFamily
          }}
        >
          {previewData.content}
        </div>
        {!compact && (
          <div className="text-xs text-gray-500 mt-2">
            Last updated: {previewData.lastUpdate}
          </div>
        )}
      </div>
    )
  }

  const renderContent = () => {
    if (isLoading) {
      return (
        <div className="flex items-center justify-center h-full">
          <RefreshCw className="h-6 w-6 animate-spin text-gray-500" />
        </div>
      )
    }

    if (error) {
      return (
        <div className="flex items-center justify-center h-full text-red-500">
          <AlertCircle className="h-6 w-6 mr-2" />
          <span className="text-sm">Error loading data</span>
        </div>
      )
    }

    switch (element.type) {
      case 'chart':
        return renderChart()
      case 'metric':
        return renderMetric()
      case 'table':
        return renderTable()
      case 'text':
        return renderText()
      case 'map':
        return (
          <div className="flex items-center justify-center h-full text-gray-500">
            <span className="text-sm">Map preview not available</span>
          </div>
        )
      default:
        return (
          <div className="flex items-center justify-center h-full text-gray-500">
            <span className="text-sm">Preview not available</span>
          </div>
        )
    }
  }

  return (
    <div 
      className="relative border rounded"
      style={{
        width: compact ? '100%' : `${element.styling.width}px`,
        height: compact ? '80px' : `${element.styling.height}px`,
        backgroundColor: element.styling.backgroundColor,
        minHeight: compact ? '80px' : '200px'
      }}
    >
      {/* Status indicator */}
      {!compact && (
        <div className="absolute top-2 right-2 z-10">
          <Badge variant={element.isActive ? 'default' : 'secondary'} className="text-xs">
            {element.isActive ? 'Active' : 'Inactive'}
          </Badge>
        </div>
      )}

      {/* Content */}
      <div className="w-full h-full">
        {renderContent()}
      </div>

      {/* Data source indicator */}
      {!compact && (
        <div className="absolute bottom-2 left-2 flex items-center space-x-1 text-xs text-gray-500">
          <Database className="h-3 w-3" />
          <span className="capitalize">{element.dataSource.type}</span>
        </div>
      )}
    </div>
  )
}