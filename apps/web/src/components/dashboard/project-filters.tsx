/**
 * Project filters component
 */
'use client'

import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
  DropdownMenuCheckboxItem,
} from '@/components/ui/dropdown-menu'
import { Filter, X } from 'lucide-react'

interface Filters {
  status: string
  tags: string[]
  dateRange: string
}

interface ProjectFiltersProps {
  filters: Filters
  onFiltersChange: (filters: Filters) => void
}

const statusOptions = [
  { value: 'all', label: 'All Projects' },
  { value: 'active', label: 'Active' },
  { value: 'archived', label: 'Archived' },
  { value: 'shared', label: 'Shared with me' },
]

const tagOptions = [
  'Marketing',
  'Sales',
  'Product',
  'Design',
  'Engineering',
  'HR',
  'Finance',
  'Strategy',
]

const dateRangeOptions = [
  { value: 'all', label: 'All time' },
  { value: 'today', label: 'Today' },
  { value: 'week', label: 'This week' },
  { value: 'month', label: 'This month' },
  { value: 'quarter', label: 'This quarter' },
]

export function ProjectFilters({ filters, onFiltersChange }: ProjectFiltersProps) {
  const [isOpen, setIsOpen] = useState(false)

  const updateFilters = (key: keyof Filters, value: any) => {
    onFiltersChange({
      ...filters,
      [key]: value,
    })
  }

  const toggleTag = (tag: string) => {
    const newTags = filters.tags.includes(tag)
      ? filters.tags.filter(t => t !== tag)
      : [...filters.tags, tag]
    updateFilters('tags', newTags)
  }

  const clearFilters = () => {
    onFiltersChange({
      status: 'all',
      tags: [],
      dateRange: 'all',
    })
  }

  const hasActiveFilters = filters.status !== 'all' || filters.tags.length > 0 || filters.dateRange !== 'all'

  return (
    <div className="flex items-center space-x-2">
      <DropdownMenu open={isOpen} onOpenChange={setIsOpen}>
        <DropdownMenuTrigger asChild>
          <Button variant="outline" size="sm" className="flex items-center gap-2">
            <Filter className="h-4 w-4" />
            Filters
            {hasActiveFilters && (
              <Badge variant="secondary" className="ml-1 h-5 w-5 rounded-full p-0 text-xs">
                {(filters.status !== 'all' ? 1 : 0) + filters.tags.length + (filters.dateRange !== 'all' ? 1 : 0)}
              </Badge>
            )}
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent className="w-64" align="end">
          {/* Status Filter */}
          <DropdownMenuLabel>Status</DropdownMenuLabel>
          {statusOptions.map((option) => (
            <DropdownMenuCheckboxItem
              key={option.value}
              checked={filters.status === option.value}
              onCheckedChange={() => updateFilters('status', option.value)}
            >
              {option.label}
            </DropdownMenuCheckboxItem>
          ))}

          <DropdownMenuSeparator />

          {/* Tags Filter */}
          <DropdownMenuLabel>Tags</DropdownMenuLabel>
          {tagOptions.map((tag) => (
            <DropdownMenuCheckboxItem
              key={tag}
              checked={filters.tags.includes(tag)}
              onCheckedChange={() => toggleTag(tag)}
            >
              {tag}
            </DropdownMenuCheckboxItem>
          ))}

          <DropdownMenuSeparator />

          {/* Date Range Filter */}
          <DropdownMenuLabel>Date Range</DropdownMenuLabel>
          {dateRangeOptions.map((option) => (
            <DropdownMenuCheckboxItem
              key={option.value}
              checked={filters.dateRange === option.value}
              onCheckedChange={() => updateFilters('dateRange', option.value)}
            >
              {option.label}
            </DropdownMenuCheckboxItem>
          ))}

          {hasActiveFilters && (
            <>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={clearFilters}>
                <X className="h-4 w-4 mr-2" />
                Clear filters
              </DropdownMenuItem>
            </>
          )}
        </DropdownMenuContent>
      </DropdownMenu>

      {/* Active filter badges */}
      {hasActiveFilters && (
        <div className="flex items-center space-x-1">
          {filters.status !== 'all' && (
            <Badge variant="secondary" className="flex items-center gap-1">
              {statusOptions.find(s => s.value === filters.status)?.label}
              <X 
                className="h-3 w-3 cursor-pointer" 
                onClick={() => updateFilters('status', 'all')}
              />
            </Badge>
          )}
          {filters.tags.map((tag) => (
            <Badge key={tag} variant="secondary" className="flex items-center gap-1">
              {tag}
              <X 
                className="h-3 w-3 cursor-pointer" 
                onClick={() => toggleTag(tag)}
              />
            </Badge>
          ))}
          {filters.dateRange !== 'all' && (
            <Badge variant="secondary" className="flex items-center gap-1">
              {dateRangeOptions.find(d => d.value === filters.dateRange)?.label}
              <X 
                className="h-3 w-3 cursor-pointer" 
                onClick={() => updateFilters('dateRange', 'all')}
              />
            </Badge>
          )}
        </div>
      )}
    </div>
  )
}