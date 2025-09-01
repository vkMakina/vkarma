"""
Slide generation service for creating slide content and AST from outlines
"""
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from uuid import uuid4, UUID

from app.services.ai import AIService
from app.core.exceptions import ProcessingError, ValidationError

logger = logging.getLogger(__name__)


class SlideGenerationService:
    """Service for generating slides from outlines and content"""
    
    def __init__(self, db_session=None):
        self.ai_service = AIService()
        self.db_session = db_session
        self.template_service = None
        if db_session:
            from app.services.template import TemplateService
            self.template_service = TemplateService(db_session)
    
    async def generate_slides_from_outline(
        self,
        outline: Dict[str, Any],
        template_id: Optional[str] = None,
        brand_kit_id: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate complete slide deck from outline"""
        
        try:
            # Validate outline structure
            self._validate_outline(outline)
            
            nodes = outline.get('nodes', [])
            if not nodes:
                raise ValidationError("No slides to generate from outline")
            
            # Generate content for each slide
            generated_slides = []
            
            for i, node in enumerate(nodes):
                if node.get('type') == 'slide':
                    # Generate detailed content using AI
                    slide_content = await self.ai_service.generate_slide_content(
                        node,
                        {
                            'audience': outline.get('audience'),
                            'tone': outline.get('tone'),
                            'language': outline.get('language', 'en')
                        },
                        i
                    )
                    
                    # Create slide AST
                    slide_ast = self._create_slide_ast(
                        node, 
                        slide_content, 
                        i, 
                        template_id, 
                        brand_kit_id,
                        options
                    )
                    
                    generated_slides.append(slide_ast)
            
            # Create deck structure
            deck_data = {
                'id': str(uuid4()),
                'title': outline.get('title', 'Generated Presentation'),
                'outline': outline,
                'slides': generated_slides,
                'template_id': template_id,
                'brand_kit_id': brand_kit_id,
                'metadata': {
                    'generated_at': datetime.utcnow().isoformat(),
                    'slide_count': len(generated_slides),
                    'estimated_duration': sum(
                        slide.get('metadata', {}).get('estimatedDuration', 2) 
                        for slide in generated_slides
                    ),
                    'generation_options': options or {}
                }
            }
            
            # Apply template and brand kit if available and template service is initialized
            if self.template_service and (template_id or brand_kit_id):
                try:
                    styled_slides = await self.template_service.apply_template_to_slides(
                        generated_slides,
                        template_id,
                        brand_kit_id,
                        options
                    )
                    deck_data['slides'] = styled_slides
                except Exception as e:
                    logger.warning(f"Failed to apply template/brand kit: {e}")
                    # Continue with unstyled slides
            
            return deck_data
            
        except Exception as e:
            logger.error(f"Slide generation failed: {e}", exc_info=True)
            if isinstance(e, (ProcessingError, ValidationError)):
                raise
            raise ProcessingError(f"Slide generation failed: {str(e)}")
    
    async def generate_single_slide(
        self,
        content: str,
        slide_type: str = "content",
        template_id: Optional[str] = None,
        brand_kit_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate a single slide from content"""
        
        try:
            # Create outline node for the slide
            node = {
                'id': str(uuid4()),
                'title': context.get('title', 'Slide'),
                'content': content,
                'type': 'slide',
                'level': 0,
                'index': 0
            }
            
            # Generate detailed content
            slide_content = await self.ai_service.generate_slide_content(
                node,
                context or {},
                0
            )
            
            # Create slide AST
            slide_ast = self._create_slide_ast(
                node,
                slide_content,
                0,
                template_id,
                brand_kit_id,
                {'slide_type': slide_type}
            )
            
            return slide_ast
            
        except Exception as e:
            logger.error(f"Single slide generation failed: {e}", exc_info=True)
            if isinstance(e, (ProcessingError, ValidationError)):
                raise
            raise ProcessingError(f"Single slide generation failed: {str(e)}")
    
    def _validate_outline(self, outline: Dict[str, Any]) -> None:
        """Validate outline structure"""
        required_fields = ['title', 'nodes']
        for field in required_fields:
            if field not in outline:
                raise ValidationError(f"Missing required outline field: {field}")
        
        nodes = outline['nodes']
        if not isinstance(nodes, list):
            raise ValidationError("Outline nodes must be a list")
        
        # Validate each node
        for i, node in enumerate(nodes):
            if not isinstance(node, dict):
                raise ValidationError(f"Node {i} must be a dictionary")
            
            if 'id' not in node:
                node['id'] = str(uuid4())  # Auto-generate if missing
            
            if 'type' not in node:
                node['type'] = 'slide'  # Default type
    
    def _create_slide_ast(
        self,
        node: Dict[str, Any],
        slide_content: Dict[str, Any],
        slide_index: int,
        template_id: Optional[str] = None,
        brand_kit_id: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create slide AST from content"""
        
        slide_type = options.get('slide_type', 'content') if options else 'content'
        
        # Base slide structure
        slide_ast = {
            'id': node['id'],
            'index': slide_index,
            'title': slide_content['title'],
            'type': slide_type,
            'layout': self._get_default_layout(slide_type),
            'layers': [],
            'hidden': False,
            'metadata': {
                'speakerNotes': slide_content.get('speakerNotes', ''),
                'visualSuggestions': slide_content.get('visualSuggestions', []),
                'estimatedDuration': slide_content.get('estimatedDuration', 2),
                'template_id': template_id,
                'brand_kit_id': brand_kit_id,
                'generated': True,
                'generation_source': 'ai'
            }
        }
        
        # Add title layer
        title_layer = self._create_title_layer(
            slide_content['title'],
            node['id'],
            brand_kit_id
        )
        slide_ast['layers'].append(title_layer)
        
        # Add content layers based on slide type
        if slide_type == 'title':
            # Title slide - minimal content
            subtitle_layer = self._create_subtitle_layer(
                slide_content.get('bullets', [''])[0] if slide_content.get('bullets') else '',
                node['id'],
                brand_kit_id
            )
            slide_ast['layers'].append(subtitle_layer)
        
        elif slide_type == 'content':
            # Content slide - bullet points or paragraphs
            content_layer = self._create_content_layer(
                slide_content.get('bullets', []),
                node['id'],
                brand_kit_id
            )
            slide_ast['layers'].append(content_layer)
        
        elif slide_type == 'section':
            # Section divider slide
            section_layer = self._create_section_layer(
                slide_content['title'],
                node['id'],
                brand_kit_id
            )
            slide_ast['layers'].append(section_layer)
        
        # Add visual elements if suggested
        visual_suggestions = slide_content.get('visualSuggestions', [])
        if visual_suggestions:
            for i, suggestion in enumerate(visual_suggestions[:2]):  # Limit to 2 visuals
                visual_layer = self._create_visual_placeholder_layer(
                    suggestion,
                    f"{node['id']}_visual_{i}",
                    i
                )
                slide_ast['layers'].append(visual_layer)
        
        return slide_ast
    
    def _get_default_layout(self, slide_type: str) -> Dict[str, Any]:
        """Get default layout for slide type"""
        
        if slide_type == 'title':
            return {
                'type': 'grid',
                'grid': {
                    'id': 'title_layout',
                    'columns': 12,
                    'rows': 8,
                    'gap': {'x': 16, 'y': 16},
                    'areas': [
                        {
                            'name': 'title',
                            'startColumn': 2,
                            'endColumn': 11,
                            'startRow': 3,
                            'endRow': 4
                        },
                        {
                            'name': 'subtitle',
                            'startColumn': 2,
                            'endColumn': 11,
                            'startRow': 5,
                            'endRow': 6
                        }
                    ]
                }
            }
        
        elif slide_type == 'section':
            return {
                'type': 'grid',
                'grid': {
                    'id': 'section_layout',
                    'columns': 12,
                    'rows': 8,
                    'gap': {'x': 16, 'y': 16},
                    'areas': [
                        {
                            'name': 'section_title',
                            'startColumn': 1,
                            'endColumn': 12,
                            'startRow': 3,
                            'endRow': 6
                        }
                    ]
                }
            }
        
        else:  # content slide
            return {
                'type': 'grid',
                'grid': {
                    'id': 'content_layout',
                    'columns': 12,
                    'rows': 8,
                    'gap': {'x': 16, 'y': 16},
                    'areas': [
                        {
                            'name': 'title',
                            'startColumn': 1,
                            'endColumn': 12,
                            'startRow': 1,
                            'endRow': 2
                        },
                        {
                            'name': 'content',
                            'startColumn': 1,
                            'endColumn': 8,
                            'startRow': 2,
                            'endRow': 8
                        },
                        {
                            'name': 'visual',
                            'startColumn': 8,
                            'endColumn': 12,
                            'startRow': 2,
                            'endRow': 6
                        }
                    ]
                }
            }
    
    def _create_title_layer(
        self,
        title: str,
        slide_id: str,
        brand_kit_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create title text layer"""
        
        return {
            'id': f"{slide_id}_title",
            'type': 'text',
            'position': {'x': 50, 'y': 50},
            'dimensions': {'width': 700, 'height': 80},
            'content': {
                'text': title,
                'format': 'plain'
            },
            'style': {
                'typography': {
                    'fontFamily': 'Inter',
                    'fontSize': 32,
                    'fontWeight': 'bold',
                    'color': '#1a1a1a',
                    'textAlign': 'left'
                },
                'background': {
                    'fill': 'transparent'
                }
            },
            'visible': True,
            'locked': False,
            'gridArea': 'title'
        }
    
    def _create_subtitle_layer(
        self,
        subtitle: str,
        slide_id: str,
        brand_kit_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create subtitle text layer"""
        
        return {
            'id': f"{slide_id}_subtitle",
            'type': 'text',
            'position': {'x': 50, 'y': 150},
            'dimensions': {'width': 700, 'height': 60},
            'content': {
                'text': subtitle,
                'format': 'plain'
            },
            'style': {
                'typography': {
                    'fontFamily': 'Inter',
                    'fontSize': 20,
                    'fontWeight': 'normal',
                    'color': '#666666',
                    'textAlign': 'left'
                },
                'background': {
                    'fill': 'transparent'
                }
            },
            'visible': True,
            'locked': False,
            'gridArea': 'subtitle'
        }
    
    def _create_content_layer(
        self,
        content_items: List[str],
        slide_id: str,
        brand_kit_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create content text layer with bullets"""
        
        # Format content as bullet points
        if isinstance(content_items, list) and content_items:
            formatted_content = '\n'.join([f"• {item}" for item in content_items])
        else:
            formatted_content = str(content_items) if content_items else "Content placeholder"
        
        return {
            'id': f"{slide_id}_content",
            'type': 'text',
            'position': {'x': 50, 'y': 150},
            'dimensions': {'width': 500, 'height': 400},
            'content': {
                'text': formatted_content,
                'format': 'plain'
            },
            'style': {
                'typography': {
                    'fontFamily': 'Inter',
                    'fontSize': 18,
                    'fontWeight': 'normal',
                    'color': '#333333',
                    'lineHeight': 1.6,
                    'textAlign': 'left'
                },
                'background': {
                    'fill': 'transparent'
                }
            },
            'visible': True,
            'locked': False,
            'gridArea': 'content'
        }
    
    def _create_section_layer(
        self,
        section_title: str,
        slide_id: str,
        brand_kit_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create section divider layer"""
        
        return {
            'id': f"{slide_id}_section",
            'type': 'text',
            'position': {'x': 50, 'y': 200},
            'dimensions': {'width': 700, 'height': 200},
            'content': {
                'text': section_title,
                'format': 'plain'
            },
            'style': {
                'typography': {
                    'fontFamily': 'Inter',
                    'fontSize': 48,
                    'fontWeight': 'bold',
                    'color': '#1a1a1a',
                    'textAlign': 'center'
                },
                'background': {
                    'fill': 'transparent'
                }
            },
            'visible': True,
            'locked': False,
            'gridArea': 'section_title'
        }
    
    def _create_visual_placeholder_layer(
        self,
        visual_suggestion: str,
        layer_id: str,
        position_index: int = 0
    ) -> Dict[str, Any]:
        """Create visual placeholder layer"""
        
        # Position based on index
        x_offset = 580 + (position_index * 10)
        y_offset = 180 + (position_index * 120)
        
        return {
            'id': layer_id,
            'type': 'shape',
            'position': {'x': x_offset, 'y': y_offset},
            'dimensions': {'width': 160, 'height': 120},
            'content': {
                'shapeType': 'rectangle',
                'description': visual_suggestion
            },
            'style': {
                'fill': '#f0f0f0',
                'border': {
                    'width': 2,
                    'style': 'dashed',
                    'color': '#cccccc'
                }
            },
            'visible': True,
            'locked': False,
            'gridArea': 'visual',
            'metadata': {
                'placeholder': True,
                'suggestion': visual_suggestion,
                'type': 'visual_placeholder'
            }
        }
    
    def estimate_generation_time(self, outline: Dict[str, Any]) -> int:
        """Estimate generation time in seconds"""
        nodes = outline.get('nodes', [])
        slide_count = len([n for n in nodes if n.get('type') == 'slide'])
        
        # Rough estimate: 3-5 seconds per slide for AI generation
        base_time = slide_count * 4
        
        # Add overhead for processing
        overhead = min(30, slide_count * 2)
        
        return base_time + overhead
    
    def get_generation_progress_steps(self, outline: Dict[str, Any]) -> List[str]:
        """Get list of progress steps for generation"""
        nodes = outline.get('nodes', [])
        slide_count = len([n for n in nodes if n.get('type') == 'slide'])
        
        steps = [
            "Validating outline structure",
            "Preparing AI generation context"
        ]
        
        for i in range(slide_count):
            steps.append(f"Generating content for slide {i + 1}")
            steps.append(f"Creating layout for slide {i + 1}")
        
        steps.extend([
            "Assembling slide deck",
            "Finalizing presentation structure",
            "Generation complete"
        ])
        
        return steps