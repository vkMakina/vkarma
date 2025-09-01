/**
 * Project card component for displaying project information
 */
'use client'

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { MoreHorizontal, Users, FileText, Clock } from 'lucide-react'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { formatDistanceToNow } from 'date-fns'

interface Project {
  id: string
  title: string
  description?: string
  deckCount: number
  lastModified: string
  thumbnail?: string
  collaborators: { id: string; name: string; avatar?: string }[]
  tags?: string[]
  status?: 'active' | 'archived' | 'shared'
}

interface ProjectCardProps {
  project: Project
  viewMode?: 'grid' | 'list'
  onClick?: () => void
}

export function ProjectCard({ project, viewMode = 'grid', onClick }: ProjectCardProps) {
  const handleCardClick = (e: React.MouseEvent) => {
    // Don't trigger card click if clicking on menu
    if ((e.target as HTMLElement).closest('[data-menu]')) {
      return
    }
    onClick?.()
  }

  if (viewMode === 'list') {
    return (
      <Card className="cursor-pointer hover:shadow-md transition-shadow" onClick={handleCardClick}>
        <CardContent className="p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4 flex-1">
              <div className="h-12 w-12 rounded-lg bg-gray-100 flex items-center justify-center">
                {project.thumbnail ? (
                  <img 
                    src={project.thumbnail} 
                    alt={project.title}
                    className="h-full w-full object-cover rounded-lg"
                  />
                ) : (
                  <FileText className="h-6 w-6 text-gray-400" />
                )}
              </div>
              
              <div className="flex-1 min-w-0">
                <div className="flex items-center space-x-2">
                  <h3 className="text-sm font-medium text-gray-900 truncate">
                    {project.title}
                  </h3>
                  {project.status && (
                    <Badge 
                      variant={project.status === 'active' ? 'default' : 'secondary'}
                      className="capitalize"
                    >
                      {project.status}
                    </Badge>
                  )}
                </div>
                {project.description && (
                  <p className="text-sm text-gray-500 truncate mt-1">
                    {project.description}
                  </p>
                )}
                <div className="flex items-center space-x-4 mt-2 text-xs text-gray-500">
                  <span className="flex items-center">
                    <FileText className="h-3 w-3 mr-1" />
                    {project.deckCount} presentations
                  </span>
                  <span className="flex items-center">
                    <Clock className="h-3 w-3 mr-1" />
                    {formatDistanceToNow(new Date(project.lastModified), { addSuffix: true })}
                  </span>
                </div>
              </div>
            </div>

            <div className="flex items-center space-x-3">
              {/* Collaborators */}
              {project.collaborators.length > 0 && (
                <div className="flex -space-x-2">
                  {project.collaborators.slice(0, 3).map((collaborator, index) => (
                    <Avatar key={collaborator.id} className="h-6 w-6 border-2 border-white">
                      <AvatarImage src={collaborator.avatar} />
                      <AvatarFallback className="text-xs">
                        {collaborator.name.split(' ').map(n => n[0]).join('')}
                      </AvatarFallback>
                    </Avatar>
                  ))}
                  {project.collaborators.length > 3 && (
                    <div className="h-6 w-6 rounded-full bg-gray-100 border-2 border-white flex items-center justify-center">
                      <span className="text-xs text-gray-500">
                        +{project.collaborators.length - 3}
                      </span>
                    </div>
                  )}
                </div>
              )}

              {/* Menu */}
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="ghost" size="sm" data-menu>
                    <MoreHorizontal className="h-4 w-4" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem>Open</DropdownMenuItem>
                  <DropdownMenuItem>Share</DropdownMenuItem>
                  <DropdownMenuItem>Duplicate</DropdownMenuItem>
                  <DropdownMenuItem>Archive</DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card className="cursor-pointer hover:shadow-md transition-shadow" onClick={handleCardClick}>
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex-1 min-w-0">
            <CardTitle className="text-lg truncate">{project.title}</CardTitle>
            {project.description && (
              <CardDescription className="mt-1 line-clamp-2">
                {project.description}
              </CardDescription>
            )}
          </div>
          
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm" data-menu>
                <MoreHorizontal className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem>Open</DropdownMenuItem>
              <DropdownMenuItem>Share</DropdownMenuItem>
              <DropdownMenuItem>Duplicate</DropdownMenuItem>
              <DropdownMenuItem>Archive</DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardHeader>

      <CardContent>
        {/* Thumbnail */}
        <div className="aspect-video rounded-lg bg-gray-100 mb-4 flex items-center justify-center">
          {project.thumbnail ? (
            <img 
              src={project.thumbnail} 
              alt={project.title}
              className="h-full w-full object-cover rounded-lg"
            />
          ) : (
            <FileText className="h-8 w-8 text-gray-400" />
          )}
        </div>

        {/* Tags */}
        {project.tags && project.tags.length > 0 && (
          <div className="flex flex-wrap gap-1 mb-3">
            {project.tags.slice(0, 3).map((tag) => (
              <Badge key={tag} variant="outline" className="text-xs">
                {tag}
              </Badge>
            ))}
            {project.tags.length > 3 && (
              <Badge variant="outline" className="text-xs">
                +{project.tags.length - 3}
              </Badge>
            )}
          </div>
        )}

        {/* Footer */}
        <div className="flex items-center justify-between text-sm text-gray-500">
          <div className="flex items-center space-x-3">
            <span className="flex items-center">
              <FileText className="h-4 w-4 mr-1" />
              {project.deckCount}
            </span>
            {project.collaborators.length > 0 && (
              <span className="flex items-center">
                <Users className="h-4 w-4 mr-1" />
                {project.collaborators.length}
              </span>
            )}
          </div>
          
          <span className="flex items-center">
            <Clock className="h-4 w-4 mr-1" />
            {formatDistanceToNow(new Date(project.lastModified), { addSuffix: true })}
          </span>
        </div>

        {/* Collaborators */}
        {project.collaborators.length > 0 && (
          <div className="flex -space-x-2 mt-3">
            {project.collaborators.slice(0, 4).map((collaborator, index) => (
              <Avatar key={collaborator.id} className="h-8 w-8 border-2 border-white">
                <AvatarImage src={collaborator.avatar} />
                <AvatarFallback className="text-xs">
                  {collaborator.name.split(' ').map(n => n[0]).join('')}
                </AvatarFallback>
              </Avatar>
            ))}
            {project.collaborators.length > 4 && (
              <div className="h-8 w-8 rounded-full bg-gray-100 border-2 border-white flex items-center justify-center">
                <span className="text-xs text-gray-500">
                  +{project.collaborators.length - 4}
                </span>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
}