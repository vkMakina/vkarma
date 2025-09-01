"""
Export service for converting slide decks to various formats (PPTX, PDF, mind-maps)
"""
import asyncio
import io
import json
import logging
import os
import tempfile
from datetime import datetime
from typing import Dict, List, Optional, Any, BinaryIO
from uuid import uuid4

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from app.core.exceptions import ProcessingError, ValidationError
from app.services.storage import StorageService

logger = logging.getLogger(__name__)


class ExportService:
    """Service for exporting slide decks to various formats"""
    
    def __init__(self):
        self.storage_service = StorageService()
    
    async def export_deck(
        self,
        deck_data: Dict[str, Any],
        export_format: str,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Export deck to specified format"""
        
        export_format = export_format.lower()
        options = options or {}
        
        if export_format not in ['pptx', 'pdf', 'mindmap']:
            raise ValidationError(f"Unsupported export format: {export_format}")
        
        try:
            # Generate export based on format
            if export_format == 'pptx':
                result = await self._export_to_pptx(deck_data, options)
            elif export_format == 'pdf':
                result = await self._export_to_pdf(deck_data, options)
            elif export_format == 'mindmap':
                result = await self._export_to_mindmap(deck_data, options)
            
            return result
            
        except Exception as e:
            logger.error(f"Export failed for format {export_format}: {e}", exc_info=True)
            if isinstance(e, (ProcessingError, ValidationError)):
                raise
            raise ProcessingError(f"Export to {export_format} failed: {str(e)}")
    
    async def _export_to_pptx(
        self,
        deck_data: Dict[str, Any],
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Export deck to PowerPoint format"""
        
        # Create presentation
        prs = Presentation()
        
        # Set slide size if specified
        slide_width = options.get('slide_width', Inches(10))
        slide_height = options.get('slide_height', Inches(7.5))
        prs.slide_width = slide_width
        prs.slide_height = slide_height
        
        slides = deck_data.get('slides', [])
        
        for slide_data in slides:
            slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout
            
            # Process each layer in the slide
            layers = slide_data.get('layers', [])
            
            for layer in layers:
                await self._add_layer_to_pptx_slide(slide, layer, options)
        
        # Save to buffer
        buffer = io.BytesIO()
        prs.save(buffer)
        buffer.seek(0)
        
        # Upload to storage
        filename = f"export_{uuid4()}.pptx"
        file_url = await self.storage_service.upload_file(
            buffer,
            filename,
            content_type="application/vnd.openxmlformats-officedocument.presentationml.presentation"
        )
        
        return {
            'format': 'pptx',
            'download_url': file_url,
            'filename': filename,
            'size_bytes': len(buffer.getvalue()),
            'slide_count': len(slides),
            'exported_at': datetime.utcnow().isoformat()
        }
    
    async def _export_to_pdf(
        self,
        deck_data: Dict[str, Any],
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Export deck to PDF format"""
        
        buffer = io.BytesIO()
        
        # Create PDF document
        page_size = A4 if options.get('page_size') == 'A4' else letter
        doc = SimpleDocTemplate(buffer, pagesize=page_size)
        
        # Build content
        story = []
        styles = getSampleStyleSheet()
        
        # Title page
        title = deck_data.get('title', 'Presentation')
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontSize=24,
            spaceAfter=30,
            alignment=1  # Center
        )
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 20))
        
        # Process slides
        slides = deck_data.get('slides', [])
        
        for i, slide_data in enumerate(slides):
            if i > 0:
                story.append(Spacer(1, 20))
            
            # Add slide content
            await self._add_slide_to_pdf(story, slide_data, styles, i + 1)
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        
        # Upload to storage
        filename = f"export_{uuid4()}.pdf"
        file_url = await self.storage_service.upload_file(
            buffer,
            filename,
            content_type="application/pdf"
        )
        
        return {
            'format': 'pdf',
            'download_url': file_url,
            'filename': filename,
            'size_bytes': len(buffer.getvalue()),
            'slide_count': len(slides),
            'exported_at': datetime.utcnow().isoformat()
        }
    
    async def _export_to_mindmap(
        self,
        deck_data: Dict[str, Any],
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Export deck to mind map format"""
        
        # Extract outline or create from slides
        outline = deck_data.get('outline')
        if not outline:
            outline = self._create_outline_from_slides(deck_data.get('slides', []))
        
        # Create mind map visualization
        fig, ax = plt.subplots(1, 1, figsize=(12, 8))
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 8)
        ax.axis('off')
        
        # Draw mind map
        await self._draw_mindmap(ax, outline, options)
        
        # Save to buffer
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=300, bbox_inches='tight')
        plt.close()
        buffer.seek(0)
        
        # Upload to storage
        filename = f"mindmap_{uuid4()}.png"
        file_url = await self.storage_service.upload_file(
            buffer,
            filename,
            content_type="image/png"
        )
        
        return {
            'format': 'mindmap',
            'download_url': file_url,
            'filename': filename,
            'size_bytes': len(buffer.getvalue()),
            'node_count': len(outline.get('nodes', [])),
            'exported_at': datetime.utcnow().isoformat()
        }
    
    async def _add_layer_to_pptx_slide(
        self,
        slide,
        layer: Dict[str, Any],
        options: Dict[str, Any]
    ) -> None:
        """Add a layer to PowerPoint slide"""
        
        layer_type = layer.get('type')
        position = layer.get('position', {'x': 0, 'y': 0})
        dimensions = layer.get('dimensions', {'width': 100, 'height': 50})
        content = layer.get('content', {})
        style = layer.get('style', {})
        
        # Convert coordinates (assuming 800x600 canvas to slide dimensions)
        left = Inches(position['x'] / 800 * 10)
        top = Inches(position['y'] / 600 * 7.5)
        width = Inches(dimensions['width'] / 800 * 10)
        height = Inches(dimensions['height'] / 600 * 7.5)
        
        if layer_type == 'text':
            # Add text box
            textbox = slide.shapes.add_textbox(left, top, width, height)
            text_frame = textbox.text_frame
            text_frame.clear()
            
            # Add text content
            text_content = content.get('text', '')
            p = text_frame.paragraphs[0]
            p.text = text_content
            
            # Apply text styling
            typography = style.get('typography', {})
            if 'fontSize' in typography:
                p.font.size = Pt(typography['fontSize'])
            if 'fontWeight' in typography and typography['fontWeight'] == 'bold':
                p.font.bold = True
            if 'color' in typography:
                color = self._parse_color(typography['color'])
                if color:
                    p.font.color.rgb = RGBColor(*color)
            
            # Text alignment
            text_align = typography.get('textAlign', 'left')
            if text_align == 'center':
                p.alignment = PP_ALIGN.CENTER
            elif text_align == 'right':
                p.alignment = PP_ALIGN.RIGHT
        
        elif layer_type == 'image':
            # Add image (placeholder for now)
            try:
                # In a real implementation, you'd download the image from src
                # For now, add a placeholder rectangle
                shape = slide.shapes.add_shape(
                    1,  # Rectangle
                    left, top, width, height
                )
                shape.fill.solid()
                shape.fill.fore_color.rgb = RGBColor(200, 200, 200)
            except Exception as e:
                logger.warning(f"Failed to add image layer: {e}")
        
        elif layer_type == 'shape':
            # Add shape
            shape_type = content.get('shapeType', 'rectangle')
            
            if shape_type == 'rectangle':
                shape = slide.shapes.add_shape(
                    1,  # Rectangle
                    left, top, width, height
                )
                
                # Apply styling
                fill_color = style.get('fill')
                if fill_color:
                    color = self._parse_color(fill_color)
                    if color:
                        shape.fill.solid()
                        shape.fill.fore_color.rgb = RGBColor(*color)
    
    async def _add_slide_to_pdf(
        self,
        story: List,
        slide_data: Dict[str, Any],
        styles,
        slide_number: int
    ) -> None:
        """Add slide content to PDF story"""
        
        # Slide title
        slide_title = f"Slide {slide_number}"
        layers = slide_data.get('layers', [])
        
        # Find title layer
        title_text = slide_title
        for layer in layers:
            if layer.get('type') == 'text':
                grid_area = layer.get('gridArea', '')
                if 'title' in grid_area.lower():
                    title_text = layer.get('content', {}).get('text', slide_title)
                    break
        
        # Add title
        title_style = ParagraphStyle(
            'SlideTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=12
        )
        story.append(Paragraph(title_text, title_style))
        
        # Add content layers
        for layer in layers:
            if layer.get('type') == 'text':
                grid_area = layer.get('gridArea', '')
                if 'title' not in grid_area.lower():  # Skip title layer
                    text_content = layer.get('content', {}).get('text', '')
                    if text_content:
                        story.append(Paragraph(text_content, styles['Normal']))
                        story.append(Spacer(1, 6))
    
    async def _draw_mindmap(
        self,
        ax,
        outline: Dict[str, Any],
        options: Dict[str, Any]
    ) -> None:
        """Draw mind map visualization"""
        
        # Central node
        title = outline.get('title', 'Presentation')
        ax.add_patch(patches.Rectangle((4, 3.5), 2, 1, 
                                     facecolor='lightblue', 
                                     edgecolor='blue', 
                                     linewidth=2))
        ax.text(5, 4, title, ha='center', va='center', fontsize=12, fontweight='bold')
        
        # Branch nodes
        nodes = outline.get('nodes', [])
        if not nodes:
            return
        
        # Calculate positions for nodes
        num_nodes = len(nodes)
        angles = [i * 2 * 3.14159 / num_nodes for i in range(num_nodes)]
        radius = 2.5
        
        for i, node in enumerate(nodes):
            if node.get('type') != 'slide':
                continue
            
            # Calculate position
            x = 5 + radius * (angles[i] if i < len(angles) else 0)
            y = 4 + radius * (angles[i] if i < len(angles) else 0)
            
            # Ensure position is within bounds
            x = max(0.5, min(9.5, x))
            y = max(0.5, min(7.5, y))
            
            # Draw node
            ax.add_patch(patches.Rectangle((x-0.5, y-0.3), 1, 0.6,
                                         facecolor='lightgreen',
                                         edgecolor='green'))
            
            # Add text
            node_title = node.get('title', f'Slide {i+1}')
            # Truncate long titles
            if len(node_title) > 15:
                node_title = node_title[:12] + '...'
            
            ax.text(x, y, node_title, ha='center', va='center', fontsize=8)
            
            # Draw connection line
            ax.plot([5, x], [4, y], 'k-', alpha=0.5, linewidth=1)
    
    def _create_outline_from_slides(self, slides: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create outline structure from slides"""
        
        nodes = []
        
        for i, slide in enumerate(slides):
            # Extract title from slide layers
            title = f"Slide {i + 1}"
            content = ""
            
            for layer in slide.get('layers', []):
                if layer.get('type') == 'text':
                    grid_area = layer.get('gridArea', '')
                    text = layer.get('content', {}).get('text', '')
                    
                    if 'title' in grid_area.lower():
                        title = text
                    elif text:
                        content = text
            
            nodes.append({
                'id': f"slide_{i}",
                'title': title,
                'content': content,
                'type': 'slide',
                'index': i
            })
        
        return {
            'title': 'Generated Presentation',
            'nodes': nodes
        }
    
    def _parse_color(self, color_str: str) -> Optional[tuple]:
        """Parse color string to RGB tuple"""
        
        if not color_str:
            return None
        
        # Handle hex colors
        if color_str.startswith('#'):
            try:
                hex_color = color_str[1:]
                if len(hex_color) == 6:
                    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
                elif len(hex_color) == 3:
                    return tuple(int(hex_color[i]*2, 16) for i in range(3))
            except ValueError:
                pass
        
        # Handle RGB colors
        if color_str.startswith('rgb(') and color_str.endswith(')'):
            try:
                rgb_str = color_str[4:-1]
                rgb_values = [int(x.strip()) for x in rgb_str.split(',')]
                if len(rgb_values) == 3:
                    return tuple(rgb_values)
            except ValueError:
                pass
        
        # Handle named colors (basic set)
        color_map = {
            'black': (0, 0, 0),
            'white': (255, 255, 255),
            'red': (255, 0, 0),
            'green': (0, 255, 0),
            'blue': (0, 0, 255),
            'yellow': (255, 255, 0),
            'cyan': (0, 255, 255),
            'magenta': (255, 0, 255),
            'gray': (128, 128, 128),
            'grey': (128, 128, 128)
        }
        
        return color_map.get(color_str.lower())
    
    def get_supported_formats(self) -> List[str]:
        """Get list of supported export formats"""
        return ['pptx', 'pdf', 'mindmap']
    
    def get_format_options(self, export_format: str) -> Dict[str, Any]:
        """Get available options for export format"""
        
        if export_format == 'pptx':
            return {
                'slide_width': {
                    'type': 'number',
                    'default': 10,
                    'description': 'Slide width in inches'
                },
                'slide_height': {
                    'type': 'number', 
                    'default': 7.5,
                    'description': 'Slide height in inches'
                },
                'include_notes': {
                    'type': 'boolean',
                    'default': False,
                    'description': 'Include speaker notes'
                }
            }
        
        elif export_format == 'pdf':
            return {
                'page_size': {
                    'type': 'string',
                    'default': 'letter',
                    'options': ['letter', 'A4'],
                    'description': 'Page size for PDF'
                },
                'include_images': {
                    'type': 'boolean',
                    'default': True,
                    'description': 'Include images in PDF'
                }
            }
        
        elif export_format == 'mindmap':
            return {
                'layout': {
                    'type': 'string',
                    'default': 'radial',
                    'options': ['radial', 'tree', 'force'],
                    'description': 'Mind map layout style'
                },
                'color_scheme': {
                    'type': 'string',
                    'default': 'default',
                    'options': ['default', 'blue', 'green', 'warm'],
                    'description': 'Color scheme for nodes'
                }
            }
        
        return {}
    
    async def validate_export_request(
        self,
        deck_data: Dict[str, Any],
        export_format: str,
        options: Dict[str, Any]
    ) -> List[str]:
        """Validate export request and return any errors"""
        
        errors = []
        
        # Check format
        if export_format not in self.get_supported_formats():
            errors.append(f"Unsupported export format: {export_format}")
        
        # Check deck data
        if not deck_data:
            errors.append("Deck data is required")
        elif 'slides' not in deck_data:
            errors.append("Deck must contain slides")
        elif len(deck_data['slides']) == 0:
            errors.append("Deck must have at least one slide")
        
        # Validate options
        if options:
            format_options = self.get_format_options(export_format)
            for key, value in options.items():
                if key in format_options:
                    option_def = format_options[key]
                    option_type = option_def.get('type')
                    
                    if option_type == 'boolean' and not isinstance(value, bool):
                        errors.append(f"Option '{key}' must be a boolean")
                    elif option_type == 'number' and not isinstance(value, (int, float)):
                        errors.append(f"Option '{key}' must be a number")
                    elif option_type == 'string' and not isinstance(value, str):
                        errors.append(f"Option '{key}' must be a string")
                    
                    # Check allowed values
                    if 'options' in option_def and value not in option_def['options']:
                        errors.append(f"Option '{key}' must be one of: {option_def['options']}")
        
        return errors