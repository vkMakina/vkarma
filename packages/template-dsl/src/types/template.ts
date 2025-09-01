import { z } from 'zod';
import { ColorSchema } from '@vkarma/slide-ast';

// Design Tokens
export const SpacingSchema = z.object({
  xs: z.number(),
  sm: z.number(),
  md: z.number(),
  lg: z.number(),
  xl: z.number(),
  '2xl': z.number(),
});

export const ColorPaletteSchema = z.object({
  primary: z.array(ColorSchema).length(10), // Primary color scale
  secondary: z.array(ColorSchema).length(10),
  neutral: z.array(ColorSchema).length(10),
  success: ColorSchema,
  warning: ColorSchema,
  error: ColorSchema,
  info: ColorSchema,
});

export const TypographyScaleSchema = z.object({
  xs: z.object({
    fontSize: z.number(),
    lineHeight: z.number(),
    letterSpacing: z.number().optional(),
  }),
  sm: z.object({
    fontSize: z.number(),
    lineHeight: z.number(),
    letterSpacing: z.number().optional(),
  }),
  base: z.object({
    fontSize: z.number(),
    lineHeight: z.number(),
    letterSpacing: z.number().optional(),
  }),
  lg: z.object({
    fontSize: z.number(),
    lineHeight: z.number(),
    letterSpacing: z.number().optional(),
  }),
  xl: z.object({
    fontSize: z.number(),
    lineHeight: z.number(),
    letterSpacing: z.number().optional(),
  }),
  '2xl': z.object({
    fontSize: z.number(),
    lineHeight: z.number(),
    letterSpacing: z.number().optional(),
  }),
  '3xl': z.object({
    fontSize: z.number(),
    lineHeight: z.number(),
    letterSpacing: z.number().optional(),
  }),
  '4xl': z.object({
    fontSize: z.number(),
    lineHeight: z.number(),
    letterSpacing: z.number().optional(),
  }),
});

export const FontFamilySchema = z.object({
  heading: z.string(),
  body: z.string(),
  monospace: z.string(),
});

export const DesignTokensSchema = z.object({
  spacing: SpacingSchema,
  colors: ColorPaletteSchema,
  typography: z.object({
    scale: TypographyScaleSchema,
    families: FontFamilySchema,
  }),
  borderRadius: z.object({
    none: z.number(),
    sm: z.number(),
    md: z.number(),
    lg: z.number(),
    full: z.number(),
  }),
  shadows: z.object({
    sm: z.string(),
    md: z.string(),
    lg: z.string(),
    xl: z.string(),
  }),
});

// Layout System
export const BreakpointSchema = z.object({
  sm: z.number(),
  md: z.number(),
  lg: z.number(),
  xl: z.number(),
});

export const GridAreaSchema = z.object({
  name: z.string(),
  startColumn: z.number().positive(),
  endColumn: z.number().positive(),
  startRow: z.number().positive(),
  endRow: z.number().positive(),
  weight: z.number().min(0).max(1).optional(), // Content distribution weight
});

export const GridSystemSchema = z.object({
  columns: z.number().positive().max(24),
  rows: z.number().positive().max(20),
  gap: z.object({
    x: z.number().min(0),
    y: z.number().min(0),
  }),
  areas: z.array(GridAreaSchema),
  responsive: z.object({
    sm: z.object({
      columns: z.number().positive().optional(),
      gap: z.object({
        x: z.number().min(0),
        y: z.number().min(0),
      }).optional(),
    }).optional(),
    md: z.object({
      columns: z.number().positive().optional(),
      gap: z.object({
        x: z.number().min(0),
        y: z.number().min(0),
      }).optional(),
    }).optional(),
  }).optional(),
});

// Content Slots
export const SlotConstraintSchema = z.object({
  minWidth: z.number().optional(),
  maxWidth: z.number().optional(),
  minHeight: z.number().optional(),
  maxHeight: z.number().optional(),
  aspectRatio: z.number().positive().optional(),
  contentTypes: z.array(z.enum(['text', 'image', 'chart', 'widget', 'shape'])).optional(),
  priority: z.number().min(0).max(10).default(5), // Layout priority
});

export const SlotDefinitionSchema = z.object({
  id: z.string(),
  name: z.string(),
  gridArea: z.string(), // Reference to grid area name
  type: z.enum(['content', 'title', 'subtitle', 'image', 'chart', 'widget', 'footer']),
  constraints: SlotConstraintSchema,
  defaultStyle: z.record(z.any()).optional(),
  required: z.boolean().default(false),
});

// Layout Rules and Constraints
export const LayoutRuleSchema = z.object({
  id: z.string(),
  name: z.string(),
  description: z.string().optional(),
  condition: z.object({
    contentType: z.string().optional(),
    slotId: z.string().optional(),
    minContentLength: z.number().optional(),
    maxContentLength: z.number().optional(),
  }),
  action: z.object({
    resizeSlot: z.boolean().optional(),
    redistributeContent: z.boolean().optional(),
    adjustSpacing: z.boolean().optional(),
    changeLayout: z.string().optional(), // Switch to different layout variant
  }),
  priority: z.number().min(0).max(10).default(5),
});

export const LayoutConstraintsSchema = z.object({
  rules: z.array(LayoutRuleSchema),
  maxSlots: z.number().positive().optional(),
  minSlots: z.number().positive().optional(),
  allowOverflow: z.boolean().default(false),
  maintainAspectRatio: z.boolean().default(true),
});

// Template Definition
export const TemplateVariantSchema = z.object({
  id: z.string(),
  name: z.string(),
  description: z.string().optional(),
  grid: GridSystemSchema,
  slots: z.array(SlotDefinitionSchema),
  constraints: LayoutConstraintsSchema.optional(),
  previewImage: z.string().optional(),
});

export const TemplateDefinitionSchema = z.object({
  id: z.string(),
  name: z.string(),
  description: z.string().optional(),
  category: z.string(),
  tags: z.array(z.string()).optional(),
  designTokens: DesignTokensSchema,
  variants: z.array(TemplateVariantSchema).min(1),
  defaultVariant: z.string(), // Reference to variant ID
  metadata: z.object({
    author: z.string().optional(),
    version: z.string().optional(),
    createdAt: z.date().optional(),
    updatedAt: z.date().optional(),
    usage: z.object({
      popularity: z.number().min(0).optional(),
      categories: z.array(z.string()).optional(),
    }).optional(),
  }).optional(),
});

// Export types
export type DesignTokens = z.infer<typeof DesignTokensSchema>;
export type ColorPalette = z.infer<typeof ColorPaletteSchema>;
export type TypographyScale = z.infer<typeof TypographyScaleSchema>;
export type FontFamily = z.infer<typeof FontFamilySchema>;
export type Spacing = z.infer<typeof SpacingSchema>;

export type GridSystem = z.infer<typeof GridSystemSchema>;
export type GridArea = z.infer<typeof GridAreaSchema>;
export type SlotDefinition = z.infer<typeof SlotDefinitionSchema>;
export type SlotConstraint = z.infer<typeof SlotConstraintSchema>;

export type LayoutRule = z.infer<typeof LayoutRuleSchema>;
export type LayoutConstraints = z.infer<typeof LayoutConstraintsSchema>;

export type TemplateVariant = z.infer<typeof TemplateVariantSchema>;
export type TemplateDefinition = z.infer<typeof TemplateDefinitionSchema>;