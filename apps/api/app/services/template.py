"""
Template and Layout service for applying templates to slides and managing templates
"""
import json
import logging
from typing import Dict, List, Optional, Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, ValidationError
from app.models import Template, BrandKit

logger = logging.getLogger(__name__)


class TemplateService:
    """Service for template management and layout application"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_template(self, template_id: str) -> Optional[Dict[str, Any]]:
        """Get template by ID"""
        result = await self.db.execute(
            select(Template).where(Template.id == template_id)
        )
        template = result.scalar_one_or_none()
        
        if not template:
            return None
        
        return {
            'id': str(template.id),
            'name': template.name,
            'category': template.category,
            'designTokens': template.tokens_json,
            'layoutDsl': template.layout_dsl,
            'previewImageUrl': template.preview_image_url,
            'isPublic': template.is_public,
            'usageCount': template.usage_count
        }
    
    async def list_templates(
        self,
        organization_id: Optional[str] = None,
        category: Optional[str] = None,
        is_public: bool = True
    ) -> List[Dict[str, Any]]:
        """List available templates"""
        query = select(Template)
        
        if is_public:
            query = query.where(Template.is_public == True)
        
        if organization_id:
            # Include organization-specific templates
            query = query.where(
                (Template.is_public == True) | 
                (Template.organization_id == organization_id)
            )
        
        if category:
            query = query.where(Template.category == category)
        
        result = await self.db.execute(query.order_by(Template.usage_count.desc()))
        templates = result.scalars().all()
        
        return [
            {
                'id': str(template.id),
                'name': template.name,
                'category': template.category,
                'designTokens': template.tokens_json,
                'layoutDsl': template.layout_dsl,
                'previewImageUrl': template.preview_image_url,
                'isPublic': template.is_public,
                'usageCount': template.usage_count
            }
            for template in templates
        ]
    
    async def get_brand_kit(self, brand_kit_id: str) -> Optional[Dict[str, Any]]:
        """Get brand kit by ID"""
        result = await self.db.execute(
            select(BrandKit).where(BrandKit.id == brand_kit_id)
        )
        brand_kit = result.scalar_one_or_none()
        
        if not brand_kit:
            return None
        
        return {
            'id': str(brand_kit.id),
            'name': brand_kit.name,
            'colors': brand_kit.colors,
            'typography': brand_kit.typography,
            'spacing': brand_kit.spacing,
            'logoUrl': brand_kit.logo_url
        }
    
    async def apply_template_to_slides(
        self,
        slides: List[Dict[str, Any]],
        template_id: Optional[str] = None,
        brand_kit_id: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Apply template and brand kit to slides"""
        
        try:
            # Get template if specified
            template_config = None
            if template_id:
                template_config = await self.get_template(template_id)
                if not template_config:
                    raise NotFoundError(f"Template {template_id} not found")
            
            # Get brand kit if specified
            brand_kit_config = None
            if brand_kit_id:
                brand_kit_config = await self.get_brand_kit(brand_kit_id)
                if not brand_kit_config:
                    raise NotFoundError(f"Brand kit {brand_kit_id} not found")
            
            # Apply template and brand kit to each slide
            styled_slides = []
            
            for slide in slides:
                styled_slide = await self.apply_template_to_slide(
                    slide,
                    template_config,
                    brand_kit_config,
                    options
                )
                styled_slides.append(styled_slide)
            
            return styled_slides
            
        except Exception as e:
            logger.error(f"Template application failed: {e}", exc_info=True)
            raise
    
    async def apply_template_to_slide(
        self,
        slide: Dict[str, Any],
        template_config: Optional[Dict[str, Any]] = None,
        brand_kit_config: Optional[Dict[str, Any]] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Apply template and brand kit to a single slide"""
        
        # Start with original slide
        styled_slide = slide.copy()
        
        # Apply template layout if available
        if template_config:
            styled_slide = self._apply_template_layout(styled_slide, template_config)
        
        # Apply brand kit styling if available
        if brand_kit_config:
            styled_slide = self._apply_brand_kit_styling(styled_slide, brand_kit_config)
        
        # Apply additional options
        if options:
            styled_slide = self._apply_styling_options(styled_slide, options)
        
        return styled_slide
    
    def _apply_template_layout(
        self,
        slide: Dict[str, Any],
        template_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply template layout to slide"""
        
        # Get template design tokens
        design_tokens = template_config.get('designTokens', {})
        layout_dsl = template_config.get('layoutDsl', {})
        
        # Update slide layout if template defines it
        if layout_dsl.get('variants'):
            # Select appropriate variant based on slide content
            variant = self._select_template_variant(slide, layout_dsl)
            if variant:
                slide['layout'] = variant.get('grid', slide.get('layout'))
        
        # Apply design tokens to layers
        if 'layers' in slide:
            for layer in slide['layers']:
                layer = self._apply_design_tokens_to_layer(layer, design_tokens)
        
        return slide
    
    def _apply_brand_kit_styling(
        self,
        slide: Dict[str, Any],
        brand_kit_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply brand kit styling to slide"""
        
        colors = brand_kit_config.get('colors', {})
        typography = brand_kit_config.get('typography', {})
        spacing = brand_kit_config.get('spacing', {})
        
        # Apply brand kit to layers
        if 'layers' in slide:
            for layer in slide['layers']:
                layer = self._apply_brand_kit_to_layer(layer, colors, typography, spacing)
        
        return slide
    
    def _apply_styling_options(
        self,
        slide: Dict[str, Any],
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply additional styling options"""
        
        # Custom color overrides
        if 'colorOverrides' in options:
            slide = self._apply_color_overrides(slide, options['colorOverrides'])
        
        # Font size scaling
        if 'fontSizeScale' in options:
            slide = self._apply_font_scaling(slide, options['fontSizeScale'])
        
        # Layout adjustments
        if 'layoutAdjustments' in options:
            slide = self._apply_layout_adjustments(slide, options['layoutAdjustments'])
        
        return slide
    
    def _select_template_variant(
        self,
        slide: Dict[str, Any],
        layout_dsl: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Select appropriate template variant for slide"""
        
        variants = layout_dsl.get('variants', [])
        if not variants:
            return None
        
        slide_type = slide.get('type', 'content')
        
        # Look for variant matching slide type
        for variant in variants:
            if variant.get('id') == slide_type or variant.get('name', '').lower() == slide_type:
                return variant
        
        # Look for variant matching content characteristics
        layers = slide.get('layers', [])
        
        # Title slide detection
        title_layers = [l for l in layers if 'title' in l.get('gridArea', '').lower()]
        if title_layers and len(layers) <= 2:
            for variant in variants:
                if 'title' in variant.get('name', '').lower():
                    return variant
        
        # Default to first variant
        return variants[0] if variants else None
    
    def _apply_design_tokens_to_layer(
        self,
        layer: Dict[str, Any],
        design_tokens: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply design tokens to layer"""
        
        if layer.get('type') == 'text':
            typography = design_tokens.get('typography', {})
            colors = design_tokens.get('colors', {})
            
            # Apply typography
            if 'style' not in layer:
                layer['style'] = {}
            if 'typography' not in layer['style']:
                layer['style']['typography'] = {}
            
            # Determine text role and apply appropriate styles
            grid_area = layer.get('gridArea', '')
            if 'title' in grid_area.lower():
                self._apply_title_typography(layer['style']['typography'], typography, colors)
            elif 'subtitle' in grid_area.lower():
                self._apply_subtitle_typography(layer['style']['typography'], typography, colors)
            else:
                self._apply_body_typography(layer['style']['typography'], typography, colors)
        
        return layer
    
    def _apply_brand_kit_to_layer(
        self,
        layer: Dict[str, Any],
        colors: Dict[str, Any],
        typography: Dict[str, Any],
        spacing: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply brand kit styling to layer"""
        
        # Apply brand colors
        if colors and layer.get('type') == 'text':
            if 'style' not in layer:
                layer['style'] = {}
            if 'typography' not in layer['style']:
                layer['style']['typography'] = {}
            
            # Use primary color for titles, neutral for body text
            grid_area = layer.get('gridArea', '')
            if 'title' in grid_area.lower():
                layer['style']['typography']['color'] = colors.get('primary', {}).get('600', '#1a1a1a')
            else:
                layer['style']['typography']['color'] = colors.get('neutral', {}).get('800', '#333333')
        
        # Apply brand typography
        if typography and layer.get('type') == 'text':
            if 'style' not in layer:
                layer['style'] = {}
            if 'typography' not in layer['style']:
                layer['style']['typography'] = {}
            
            # Apply brand fonts
            grid_area = layer.get('gridArea', '')
            if 'title' in grid_area.lower():
                layer['style']['typography']['fontFamily'] = typography.get('heading', {}).get('fontFamily', 'Inter')
            else:
                layer['style']['typography']['fontFamily'] = typography.get('body', {}).get('fontFamily', 'Inter')
        
        return layer
    
    def _apply_title_typography(
        self,
        typography_style: Dict[str, Any],
        typography_tokens: Dict[str, Any],
        color_tokens: Dict[str, Any]
    ) -> None:
        """Apply title typography styles"""
        families = typography_tokens.get('families', {})
        scale = typography_tokens.get('scale', {})
        colors = color_tokens.get('primary', {})
        
        typography_style.update({
            'fontFamily': families.get('heading', 'Inter'),
            'fontSize': scale.get('2xl', {}).get('fontSize', 32),
            'fontWeight': 'bold',
            'color': colors.get('600', '#1a1a1a')
        })
    
    def _apply_subtitle_typography(
        self,
        typography_style: Dict[str, Any],
        typography_tokens: Dict[str, Any],
        color_tokens: Dict[str, Any]
    ) -> None:
        """Apply subtitle typography styles"""
        families = typography_tokens.get('families', {})
        scale = typography_tokens.get('scale', {})
        colors = color_tokens.get('neutral', {})
        
        typography_style.update({
            'fontFamily': families.get('heading', 'Inter'),
            'fontSize': scale.get('lg', {}).get('fontSize', 20),
            'fontWeight': 'normal',
            'color': colors.get('600', '#666666')
        })
    
    def _apply_body_typography(
        self,
        typography_style: Dict[str, Any],
        typography_tokens: Dict[str, Any],
        color_tokens: Dict[str, Any]
    ) -> None:
        """Apply body typography styles"""
        families = typography_tokens.get('families', {})
        scale = typography_tokens.get('scale', {})
        colors = color_tokens.get('neutral', {})
        
        typography_style.update({
            'fontFamily': families.get('body', 'Inter'),
            'fontSize': scale.get('base', {}).get('fontSize', 18),
            'fontWeight': 'normal',
            'color': colors.get('800', '#333333')
        })
    
    def _apply_color_overrides(
        self,
        slide: Dict[str, Any],
        color_overrides: Dict[str, str]
    ) -> Dict[str, Any]:
        """Apply color overrides to slide"""
        
        if 'layers' in slide:
            for layer in slide['layers']:
                if layer.get('type') == 'text' and 'style' in layer:
                    typography = layer['style'].get('typography', {})
                    current_color = typography.get('color', '#000000')
                    
                    # Apply color overrides
                    for old_color, new_color in color_overrides.items():
                        if current_color == old_color:
                            typography['color'] = new_color
        
        return slide
    
    def _apply_font_scaling(
        self,
        slide: Dict[str, Any],
        scale_factor: float
    ) -> Dict[str, Any]:
        """Apply font size scaling to slide"""
        
        if 'layers' in slide:
            for layer in slide['layers']:
                if layer.get('type') == 'text' and 'style' in layer:
                    typography = layer['style'].get('typography', {})
                    if 'fontSize' in typography:
                        typography['fontSize'] = int(typography['fontSize'] * scale_factor)
        
        return slide
    
    def _apply_layout_adjustments(
        self,
        slide: Dict[str, Any],
        adjustments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply layout adjustments to slide"""
        
        # Apply margin/padding adjustments
        if 'margins' in adjustments:
            margins = adjustments['margins']
            if 'layers' in slide:
                for layer in slide['layers']:
                    if 'position' in layer:
                        layer['position']['x'] += margins.get('left', 0)
                        layer['position']['y'] += margins.get('top', 0)
        
        return slide
    
    async def validate_template(self, template_data: Dict[str, Any]) -> List[str]:
        """Validate template structure and return any errors"""
        errors = []
        
        # Check required fields
        required_fields = ['name', 'designTokens', 'layoutDsl']
        for field in required_fields:
            if field not in template_data:
                errors.append(f"Missing required field: {field}")
        
        # Validate design tokens structure
        if 'designTokens' in template_data:
            design_tokens = template_data['designTokens']
            if not isinstance(design_tokens, dict):
                errors.append("designTokens must be an object")
            else:
                # Check for required token categories
                required_categories = ['colors', 'typography', 'spacing']
                for category in required_categories:
                    if category not in design_tokens:
                        errors.append(f"Missing design token category: {category}")
        
        # Validate layout DSL structure
        if 'layoutDsl' in template_data:
            layout_dsl = template_data['layoutDsl']
            if not isinstance(layout_dsl, dict):
                errors.append("layoutDsl must be an object")
            else:
                if 'variants' not in layout_dsl:
                    errors.append("layoutDsl must contain variants")
                elif not isinstance(layout_dsl['variants'], list):
                    errors.append("variants must be an array")
        
        return errors
    
    async def create_template_from_slides(
        self,
        slides: List[Dict[str, Any]],
        name: str,
        category: str = "custom",
        organization_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a template from existing slides"""
        
        # Extract design patterns from slides
        design_tokens = self._extract_design_tokens_from_slides(slides)
        layout_dsl = self._extract_layout_patterns_from_slides(slides)
        
        template_data = {
            'name': name,
            'category': category,
            'designTokens': design_tokens,
            'layoutDsl': layout_dsl,
            'isPublic': False,
            'organization_id': organization_id
        }
        
        # Validate the generated template
        errors = await self.validate_template(template_data)
        if errors:
            raise ValidationError(f"Generated template is invalid: {', '.join(errors)}")
        
        return template_data
    
    def _extract_design_tokens_from_slides(self, slides: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract design tokens from slides"""
        
        # Collect all typography and color usage
        fonts = set()
        colors = set()
        font_sizes = set()
        
        for slide in slides:
            for layer in slide.get('layers', []):
                if layer.get('type') == 'text' and 'style' in layer:
                    typography = layer['style'].get('typography', {})
                    
                    if 'fontFamily' in typography:
                        fonts.add(typography['fontFamily'])
                    if 'color' in typography:
                        colors.add(typography['color'])
                    if 'fontSize' in typography:
                        font_sizes.add(typography['fontSize'])
        
        # Generate design tokens
        return {
            'colors': {
                'primary': {'600': list(colors)[0] if colors else '#1a1a1a'},
                'neutral': {'800': '#333333', '600': '#666666'}
            },
            'typography': {
                'families': {
                    'heading': list(fonts)[0] if fonts else 'Inter',
                    'body': list(fonts)[0] if fonts else 'Inter'
                },
                'scale': {
                    'base': {'fontSize': 18},
                    'lg': {'fontSize': 20},
                    '2xl': {'fontSize': 32}
                }
            },
            'spacing': {
                'xs': 4,
                'sm': 8,
                'md': 16,
                'lg': 24,
                'xl': 32
            }
        }
    
    def _extract_layout_patterns_from_slides(self, slides: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract layout patterns from slides"""
        
        variants = []
        
        # Group slides by layout pattern
        layout_groups = {}
        for slide in slides:
            layout_key = self._get_layout_signature(slide)
            if layout_key not in layout_groups:
                layout_groups[layout_key] = []
            layout_groups[layout_key].append(slide)
        
        # Create variants from layout groups
        for i, (layout_key, group_slides) in enumerate(layout_groups.items()):
            variant = self._create_variant_from_slides(group_slides, f"variant_{i}")
            variants.append(variant)
        
        return {
            'variants': variants,
            'defaultVariant': variants[0]['id'] if variants else 'default'
        }
    
    def _get_layout_signature(self, slide: Dict[str, Any]) -> str:
        """Get a signature for slide layout pattern"""
        layers = slide.get('layers', [])
        
        # Create signature based on layer types and positions
        signature_parts = []
        for layer in layers:
            layer_type = layer.get('type', 'unknown')
            grid_area = layer.get('gridArea', 'none')
            signature_parts.append(f"{layer_type}:{grid_area}")
        
        return '|'.join(sorted(signature_parts))
    
    def _create_variant_from_slides(
        self,
        slides: List[Dict[str, Any]],
        variant_id: str
    ) -> Dict[str, Any]:
        """Create template variant from slides"""
        
        # Use first slide as template
        template_slide = slides[0]
        layout = template_slide.get('layout', {})
        
        # Extract slots from layers
        slots = []
        for layer in template_slide.get('layers', []):
            slot = {
                'id': layer.get('id', f"slot_{len(slots)}"),
                'type': self._infer_slot_type(layer),
                'gridArea': layer.get('gridArea', 'content'),
                'constraints': {
                    'required': True,
                    'priority': 5
                }
            }
            slots.append(slot)
        
        return {
            'id': variant_id,
            'name': f"Variant {variant_id}",
            'description': f"Layout pattern extracted from {len(slides)} slides",
            'grid': layout.get('grid', {
                'columns': 12,
                'rows': 8,
                'gap': {'x': 16, 'y': 16},
                'areas': []
            }),
            'slots': slots
        }
    
    def _infer_slot_type(self, layer: Dict[str, Any]) -> str:
        """Infer slot type from layer"""
        
        layer_type = layer.get('type', 'content')
        grid_area = layer.get('gridArea', '').lower()
        
        if 'title' in grid_area:
            return 'title'
        elif 'subtitle' in grid_area:
            return 'subtitle'
        elif layer_type == 'image':
            return 'image'
        elif layer_type == 'chart':
            return 'chart'
        elif layer_type == 'widget':
            return 'widget'
        else:
            return 'content'