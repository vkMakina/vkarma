import { v4 as uuidv4 } from 'uuid';
import { Slide, Layer, OutlineStructure } from '@vkarma/slide-ast';
import { TemplateDefinition, TemplateVariant, SlotDefinition, DesignTokens } from '../types/template.js';

export interface LayoutEngineOptions {
  preferredVariant?: string;
  maxSlots?: number;
  allowOverflow?: boolean;
  debugMode?: boolean;
}

export interface ContentMapping {
  slotId: string;
  content: {
    type: 'text' | 'image' | 'chart' | 'widget';
    data: any;
    style?: any;
  };
}

export interface LayoutResult {
  slide: Slide;
  mappings: ContentMapping[];
  warnings: string[];
  usedVariant: string;
}

export class LayoutEngine {
  private template: TemplateDefinition;
  private debugMode: boolean;

  constructor(template: TemplateDefinition, options: LayoutEngineOptions = {}) {
    this.template = template;
    this.debugMode = options.debugMode || false;
  }

  /**
   * Apply template to content and generate a slide
   */
  public applyTemplate(
    content: any,
    options: LayoutEngineOptions = {}
  ): LayoutResult {
    const variant = this.selectVariant(content, options);
    const mappings = this.mapContentToSlots(content, variant);
    const slide = this.generateSlide(variant, mappings);
    
    return {
      slide,
      mappings,
      warnings: [],
      usedVariant: variant.id,
    };
  }

  /**
   * Generate slides from outline structure
   */
  public generateSlidesFromOutline(
    outline: OutlineStructure,
    options: LayoutEngineOptions = {}
  ): LayoutResult[] {
    const results: LayoutResult[] = [];

    // Title slide
    if (outline.title) {
      const titleContent = {
        title: outline.title,
        subtitle: outline.audience ? `For ${outline.audience}` : undefined,
      };
      results.push(this.applyTemplate(titleContent, { 
        ...options, 
        preferredVariant: 'title' 
      }));
    }

    // Content slides from outline nodes
    const contentNodes = outline.nodes.filter(node => node.type === 'slide');
    
    contentNodes.forEach((node, index) => {
      const slideContent = {
        title: node.title,
        content: node.content,
        bullets: node.children?.map(child => child.content) || [],
        speakerNotes: node.speakerNotes,
        index: index + 1,
      };

      const variant = this.selectVariantForContent(slideContent);
      results.push(this.applyTemplate(slideContent, {
        ...options,
        preferredVariant: variant,
      }));
    });

    return results;
  }

  /**
   * Select the best template variant for given content
   */
  private selectVariant(content: any, options: LayoutEngineOptions): TemplateVariant {
    const preferredVariant = options.preferredVariant;
    
    if (preferredVariant) {
      const variant = this.template.variants.find(v => v.id === preferredVariant);
      if (variant) return variant;
    }

    // Default selection logic based on content
    return this.selectVariantForContent(content);
  }

  private selectVariantForContent(content: any): TemplateVariant {
    // Simple heuristics for variant selection
    if (content.title && !content.content) {
      // Title-only content
      const titleVariant = this.template.variants.find(v => 
        v.name.toLowerCase().includes('title') || 
        v.id.includes('title')
      );
      if (titleVariant) return titleVariant;
    }

    if (content.bullets && content.bullets.length > 0) {
      // Bullet point content
      const bulletVariant = this.template.variants.find(v => 
        v.name.toLowerCase().includes('bullet') || 
        v.id.includes('list')
      );
      if (bulletVariant) return bulletVariant;
    }

    if (content.image || content.chart) {
      // Visual content
      const visualVariant = this.template.variants.find(v => 
        v.name.toLowerCase().includes('visual') || 
        v.id.includes('image')
      );
      if (visualVariant) return visualVariant;
    }

    // Default to first variant or default variant
    const defaultVariant = this.template.variants.find(v => v.id === this.template.defaultVariant);
    return defaultVariant || this.template.variants[0];
  }

  /**
   * Map content to template slots
   */
  private mapContentToSlots(content: any, variant: TemplateVariant): ContentMapping[] {
    const mappings: ContentMapping[] = [];
    const slots = variant.slots.sort((a, b) => (b.constraints.priority || 5) - (a.constraints.priority || 5));

    // Priority mapping
    for (const slot of slots) {
      const mapping = this.mapContentToSlot(content, slot);
      if (mapping) {
        mappings.push(mapping);
      }
    }

    return mappings;
  }

  private mapContentToSlot(content: any, slot: SlotDefinition): ContentMapping | null {
    switch (slot.type) {
      case 'title':
        if (content.title) {
          return {
            slotId: slot.id,
            content: {
              type: 'text',
              data: { text: content.title },
              style: this.getSlotStyle(slot, 'title'),
            },
          };
        }
        break;

      case 'subtitle':
        if (content.subtitle) {
          return {
            slotId: slot.id,
            content: {
              type: 'text',
              data: { text: content.subtitle },
              style: this.getSlotStyle(slot, 'subtitle'),
            },
          };
        }
        break;

      case 'content':
        if (content.content) {
          return {
            slotId: slot.id,
            content: {
              type: 'text',
              data: { text: content.content },
              style: this.getSlotStyle(slot, 'body'),
            },
          };
        }
        if (content.bullets && content.bullets.length > 0) {
          const bulletText = content.bullets.map((bullet: string) => `• ${bullet}`).join('\n');
          return {
            slotId: slot.id,
            content: {
              type: 'text',
              data: { text: bulletText },
              style: this.getSlotStyle(slot, 'body'),
            },
          };
        }
        break;

      case 'image':
        if (content.image) {
          return {
            slotId: slot.id,
            content: {
              type: 'image',
              data: { src: content.image.src, alt: content.image.alt },
            },
          };
        }
        break;

      case 'chart':
        if (content.chart) {
          return {
            slotId: slot.id,
            content: {
              type: 'chart',
              data: content.chart,
            },
          };
        }
        break;

      case 'widget':
        if (content.widget) {
          return {
            slotId: slot.id,
            content: {
              type: 'widget',
              data: content.widget,
            },
          };
        }
        break;
    }

    return null;
  }

  /**
   * Generate slide from variant and content mappings
   */
  private generateSlide(variant: TemplateVariant, mappings: ContentMapping[]): Slide {
    const slide: Slide = {
      id: uuidv4(),
      index: 0,
      layout: {
        type: 'grid',
        grid: {
          id: variant.grid.areas[0]?.name || 'default',
          columns: variant.grid.columns,
          rows: variant.grid.rows,
          gap: variant.grid.gap,
          areas: variant.grid.areas,
        },
      },
      layers: [],
      hidden: false,
      createdAt: new Date(),
      updatedAt: new Date(),
    };

    // Generate layers from mappings
    mappings.forEach(mapping => {
      const slot = variant.slots.find(s => s.id === mapping.slotId);
      if (!slot) return;

      const gridArea = variant.grid.areas.find(area => area.name === slot.gridArea);
      if (!gridArea) return;

      const layer = this.createLayerFromMapping(mapping, slot, gridArea, variant.grid);
      if (layer) {
        slide.layers.push(layer);
      }
    });

    return slide;
  }

  private createLayerFromMapping(
    mapping: ContentMapping,
    slot: SlotDefinition,
    gridArea: any,
    grid: any
  ): Layer | null {
    const { content } = mapping;
    
    // Calculate position and dimensions from grid
    const cellWidth = 800 / grid.columns; // Assume 800px slide width
    const cellHeight = 600 / grid.rows;   // Assume 600px slide height
    
    const position = {
      x: (gridArea.startColumn - 1) * cellWidth + grid.gap.x,
      y: (gridArea.startRow - 1) * cellHeight + grid.gap.y,
    };
    
    const dimensions = {
      width: (gridArea.endColumn - gridArea.startColumn) * cellWidth - grid.gap.x,
      height: (gridArea.endRow - gridArea.startRow) * cellHeight - grid.gap.y,
    };

    const baseLayer = {
      id: uuidv4(),
      position,
      dimensions,
      visible: true,
      locked: false,
    };

    switch (content.type) {
      case 'text':
        return {
          ...baseLayer,
          type: 'text' as const,
          content: {
            text: content.data.text,
          },
          style: {
            typography: content.style || this.getDefaultTypography(),
          },
        };

      case 'image':
        return {
          ...baseLayer,
          type: 'image' as const,
          content: {
            src: content.data.src,
            alt: content.data.alt || '',
          },
          style: {
            objectFit: 'cover' as const,
          },
        };

      case 'chart':
        return {
          ...baseLayer,
          type: 'chart' as const,
          content: {
            chartType: content.data.chartType || 'bar',
            datasets: content.data.datasets || [],
          },
          style: {},
        };

      case 'widget':
        return {
          ...baseLayer,
          type: 'widget' as const,
          content: {
            widgetType: content.data.widgetType,
            config: content.data.config || {},
          },
          style: {},
        };

      default:
        return null;
    }
  }

  private getSlotStyle(slot: SlotDefinition, textType: 'title' | 'subtitle' | 'body') {
    const tokens = this.template.designTokens;
    
    switch (textType) {
      case 'title':
        return {
          fontFamily: tokens.typography.families.heading,
          fontSize: tokens.typography.scale['2xl'].fontSize,
          fontWeight: 'bold',
          color: tokens.colors.primary[8],
        };
      case 'subtitle':
        return {
          fontFamily: tokens.typography.families.heading,
          fontSize: tokens.typography.scale.lg.fontSize,
          fontWeight: 'normal',
          color: tokens.colors.neutral[6],
        };
      case 'body':
        return {
          fontFamily: tokens.typography.families.body,
          fontSize: tokens.typography.scale.base.fontSize,
          fontWeight: 'normal',
          color: tokens.colors.neutral[8],
        };
    }
  }

  private getDefaultTypography() {
    const tokens = this.template.designTokens;
    return {
      fontFamily: tokens.typography.families.body,
      fontSize: tokens.typography.scale.base.fontSize,
      fontWeight: 'normal' as const,
      color: tokens.colors.neutral[8],
    };
  }
}