import { v4 as uuidv4 } from 'uuid';
import { TemplateDefinition, DesignTokens, TemplateVariant } from '../types/template.js';

/**
 * Create default design tokens
 */
export function createDefaultDesignTokens(): DesignTokens {
  return {
    spacing: {
      xs: 4,
      sm: 8,
      md: 16,
      lg: 24,
      xl: 32,
      '2xl': 48,
    },
    colors: {
      primary: [
        '#f0f9ff', '#e0f2fe', '#bae6fd', '#7dd3fc', '#38bdf8',
        '#0ea5e9', '#0284c7', '#0369a1', '#075985', '#0c4a6e'
      ],
      secondary: [
        '#fefce8', '#fef3c7', '#fed7aa', '#fdba74', '#fb923c',
        '#f97316', '#ea580c', '#dc2626', '#b91c1c', '#991b1b'
      ],
      neutral: [
        '#fafafa', '#f5f5f5', '#e5e5e5', '#d4d4d4', '#a3a3a3',
        '#737373', '#525252', '#404040', '#262626', '#171717'
      ],
      success: '#10b981',
      warning: '#f59e0b',
      error: '#ef4444',
      info: '#3b82f6',
    },
    typography: {
      scale: {
        xs: { fontSize: 12, lineHeight: 1.4 },
        sm: { fontSize: 14, lineHeight: 1.4 },
        base: { fontSize: 16, lineHeight: 1.5 },
        lg: { fontSize: 18, lineHeight: 1.5 },
        xl: { fontSize: 20, lineHeight: 1.5 },
        '2xl': { fontSize: 24, lineHeight: 1.4 },
        '3xl': { fontSize: 30, lineHeight: 1.3 },
        '4xl': { fontSize: 36, lineHeight: 1.2 },
      },
      families: {
        heading: 'Inter, system-ui, sans-serif',
        body: 'Inter, system-ui, sans-serif',
        monospace: 'JetBrains Mono, monospace',
      },
    },
    borderRadius: {
      none: 0,
      sm: 4,
      md: 8,
      lg: 12,
      full: 9999,
    },
    shadows: {
      sm: '0 1px 2px 0 rgba(0, 0, 0, 0.05)',
      md: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
      lg: '0 10px 15px -3px rgba(0, 0, 0, 0.1)',
      xl: '0 20px 25px -5px rgba(0, 0, 0, 0.1)',
    },
  };
}

/**
 * Create a basic presentation template
 */
export function createBasicTemplate(): TemplateDefinition {
  const designTokens = createDefaultDesignTokens();

  return {
    id: uuidv4(),
    name: 'Modern Professional',
    description: 'Clean and professional template for business presentations',
    category: 'business',
    tags: ['professional', 'clean', 'modern'],
    designTokens,
    variants: [
      createTitleSlideVariant(),
      createContentSlideVariant(),
      createTwoColumnVariant(),
      createImageContentVariant(),
    ],
    defaultVariant: 'content',
    metadata: {
      author: 'VKarma',
      version: '1.0.0',
      createdAt: new Date(),
      updatedAt: new Date(),
    },
  };
}

function createTitleSlideVariant(): TemplateVariant {
  return {
    id: 'title',
    name: 'Title Slide',
    description: 'Opening slide with title and subtitle',
    grid: {
      columns: 12,
      rows: 8,
      gap: { x: 16, y: 16 },
      areas: [
        {
          name: 'title',
          startColumn: 2,
          endColumn: 11,
          startRow: 3,
          endRow: 4,
          weight: 1,
        },
        {
          name: 'subtitle',
          startColumn: 2,
          endColumn: 11,
          startRow: 4,
          endRow: 5,
          weight: 0.7,
        },
        {
          name: 'footer',
          startColumn: 2,
          endColumn: 11,
          startRow: 7,
          endRow: 8,
          weight: 0.3,
        },
      ],
    },
    slots: [
      {
        id: 'title',
        name: 'Main Title',
        gridArea: 'title',
        type: 'title',
        constraints: {
          priority: 10,
          contentTypes: ['text'],
        },
        required: true,
      },
      {
        id: 'subtitle',
        name: 'Subtitle',
        gridArea: 'subtitle',
        type: 'subtitle',
        constraints: {
          priority: 8,
          contentTypes: ['text'],
        },
        required: false,
      },
      {
        id: 'footer',
        name: 'Footer',
        gridArea: 'footer',
        type: 'footer',
        constraints: {
          priority: 3,
          contentTypes: ['text'],
        },
        required: false,
      },
    ],
  };
}

function createContentSlideVariant(): TemplateVariant {
  return {
    id: 'content',
    name: 'Content Slide',
    description: 'Standard slide with title and content area',
    grid: {
      columns: 12,
      rows: 8,
      gap: { x: 16, y: 16 },
      areas: [
        {
          name: 'title',
          startColumn: 1,
          endColumn: 12,
          startRow: 1,
          endRow: 2,
          weight: 0.8,
        },
        {
          name: 'content',
          startColumn: 1,
          endColumn: 12,
          startRow: 2,
          endRow: 8,
          weight: 1,
        },
      ],
    },
    slots: [
      {
        id: 'title',
        name: 'Title',
        gridArea: 'title',
        type: 'title',
        constraints: {
          priority: 9,
          contentTypes: ['text'],
        },
        required: true,
      },
      {
        id: 'content',
        name: 'Main Content',
        gridArea: 'content',
        type: 'content',
        constraints: {
          priority: 10,
          contentTypes: ['text'],
        },
        required: true,
      },
    ],
  };
}

function createTwoColumnVariant(): TemplateVariant {
  return {
    id: 'two-column',
    name: 'Two Column',
    description: 'Slide with title and two content columns',
    grid: {
      columns: 12,
      rows: 8,
      gap: { x: 16, y: 16 },
      areas: [
        {
          name: 'title',
          startColumn: 1,
          endColumn: 12,
          startRow: 1,
          endRow: 2,
          weight: 0.8,
        },
        {
          name: 'left-content',
          startColumn: 1,
          endColumn: 6,
          startRow: 2,
          endRow: 8,
          weight: 1,
        },
        {
          name: 'right-content',
          startColumn: 7,
          endColumn: 12,
          startRow: 2,
          endRow: 8,
          weight: 1,
        },
      ],
    },
    slots: [
      {
        id: 'title',
        name: 'Title',
        gridArea: 'title',
        type: 'title',
        constraints: {
          priority: 9,
          contentTypes: ['text'],
        },
        required: true,
      },
      {
        id: 'left-content',
        name: 'Left Content',
        gridArea: 'left-content',
        type: 'content',
        constraints: {
          priority: 8,
          contentTypes: ['text', 'chart'],
        },
        required: false,
      },
      {
        id: 'right-content',
        name: 'Right Content',
        gridArea: 'right-content',
        type: 'content',
        constraints: {
          priority: 8,
          contentTypes: ['text', 'image'],
        },
        required: false,
      },
    ],
  };
}

function createImageContentVariant(): TemplateVariant {
  return {
    id: 'image-content',
    name: 'Image with Content',
    description: 'Slide with large image and accompanying text',
    grid: {
      columns: 12,
      rows: 8,
      gap: { x: 16, y: 16 },
      areas: [
        {
          name: 'title',
          startColumn: 1,
          endColumn: 12,
          startRow: 1,
          endRow: 2,
          weight: 0.8,
        },
        {
          name: 'image',
          startColumn: 1,
          endColumn: 8,
          startRow: 2,
          endRow: 8,
          weight: 1,
        },
        {
          name: 'content',
          startColumn: 8,
          endColumn: 12,
          startRow: 2,
          endRow: 8,
          weight: 0.8,
        },
      ],
    },
    slots: [
      {
        id: 'title',
        name: 'Title',
        gridArea: 'title',
        type: 'title',
        constraints: {
          priority: 9,
          contentTypes: ['text'],
        },
        required: true,
      },
      {
        id: 'image',
        name: 'Main Image',
        gridArea: 'image',
        type: 'image',
        constraints: {
          priority: 9,
          contentTypes: ['image'],
          aspectRatio: 16/9,
        },
        required: true,
      },
      {
        id: 'content',
        name: 'Content',
        gridArea: 'content',
        type: 'content',
        constraints: {
          priority: 7,
          contentTypes: ['text'],
        },
        required: false,
      },
    ],
  };
}

/**
 * Create a minimalist template
 */
export function createMinimalistTemplate(): TemplateDefinition {
  const designTokens = createDefaultDesignTokens();
  
  // Override colors for minimalist theme
  designTokens.colors.primary = [
    '#fafafa', '#f5f5f5', '#e5e5e5', '#d4d4d4', '#a3a3a3',
    '#737373', '#525252', '#404040', '#262626', '#171717'
  ];

  return {
    id: uuidv4(),
    name: 'Minimalist',
    description: 'Clean minimalist template with subtle styling',
    category: 'minimal',
    tags: ['minimal', 'clean', 'typography'],
    designTokens,
    variants: [
      createTitleSlideVariant(),
      createContentSlideVariant(),
    ],
    defaultVariant: 'content',
    metadata: {
      author: 'VKarma',
      version: '1.0.0',
      createdAt: new Date(),
      updatedAt: new Date(),
    },
  };
}

/**
 * Validate template structure
 */
export function validateTemplate(template: TemplateDefinition): string[] {
  const errors: string[] = [];

  // Check if default variant exists
  const hasDefaultVariant = template.variants.some(v => v.id === template.defaultVariant);
  if (!hasDefaultVariant) {
    errors.push(`Default variant '${template.defaultVariant}' not found in variants`);
  }

  // Validate each variant
  template.variants.forEach(variant => {
    // Check grid areas reference valid slots
    variant.slots.forEach(slot => {
      const hasGridArea = variant.grid.areas.some(area => area.name === slot.gridArea);
      if (!hasGridArea) {
        errors.push(`Slot '${slot.id}' references non-existent grid area '${slot.gridArea}'`);
      }
    });

    // Check grid area boundaries
    variant.grid.areas.forEach(area => {
      if (area.startColumn > area.endColumn) {
        errors.push(`Grid area '${area.name}' has invalid column range`);
      }
      if (area.startRow > area.endRow) {
        errors.push(`Grid area '${area.name}' has invalid row range`);
      }
      if (area.endColumn > variant.grid.columns) {
        errors.push(`Grid area '${area.name}' exceeds grid columns`);
      }
      if (area.endRow > variant.grid.rows) {
        errors.push(`Grid area '${area.name}' exceeds grid rows`);
      }
    });
  });

  return errors;
}