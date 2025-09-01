import { z } from 'zod';
import { LayerSchema, AnimationSchema } from './layers.js';
import { PositionSchema, DimensionsSchema } from './common.js';

// Layout Configuration
export const GridDefinitionSchema = z.object({
  id: z.string(),
  columns: z.number().positive(),
  rows: z.number().positive(),
  gap: z.object({
    x: z.number().min(0),
    y: z.number().min(0),
  }),
  areas: z.array(z.object({
    name: z.string(),
    startColumn: z.number().positive(),
    endColumn: z.number().positive(),
    startRow: z.number().positive(),
    endRow: z.number().positive(),
  })),
});

export const LayoutConfigSchema = z.object({
  type: z.enum(['grid', 'flex', 'absolute']),
  grid: GridDefinitionSchema.optional(),
  padding: z.object({
    top: z.number().min(0),
    right: z.number().min(0),
    bottom: z.number().min(0),
    left: z.number().min(0),
  }).optional(),
  backgroundColor: z.string().optional(),
  backgroundImage: z.string().optional(),
});

// Dynamic Binding
export const RefreshPolicySchema = z.object({
  intervalSeconds: z.number().positive().optional(),
  onSlideLoad: z.boolean().default(true),
  onDeckOpen: z.boolean().default(true),
  maxRetries: z.number().min(0).default(3),
});

export const DynamicBindingSchema = z.object({
  id: z.string(),
  name: z.string(),
  sourceType: z.enum(['url', 'sheets', 'api', 'variable']),
  config: z.record(z.any()), // Source-specific configuration
  refreshPolicy: RefreshPolicySchema,
  fallbackData: z.any().optional(),
  lastFetched: z.date().optional(),
  errorCount: z.number().min(0).default(0),
});

// Slide
export const SlideSchema = z.object({
  id: z.string(),
  index: z.number().min(0),
  title: z.string().optional(),
  notes: z.string().optional(),
  layout: LayoutConfigSchema,
  layers: z.array(LayerSchema),
  animations: z.array(AnimationSchema).optional(),
  dynamicBindings: z.array(DynamicBindingSchema).optional(),
  hidden: z.boolean().default(false),
  metadata: z.record(z.any()).optional(),
  createdAt: z.date().optional(),
  updatedAt: z.date().optional(),
});

// Deck
export const ShareSettingsSchema = z.object({
  public: z.boolean().default(false),
  password: z.string().optional(),
  permissions: z.object({
    view: z.boolean().default(true),
    comment: z.boolean().default(false),
    edit: z.boolean().default(false),
  }),
  expiresAt: z.date().optional(),
  allowDownload: z.boolean().default(false),
  trackViews: z.boolean().default(true),
});

export const ExportStatusSchema = z.object({
  format: z.enum(['pptx', 'pdf', 'mindmap']),
  status: z.enum(['pending', 'processing', 'completed', 'failed']),
  url: z.string().optional(),
  error: z.string().optional(),
  createdAt: z.date(),
  completedAt: z.date().optional(),
});

export const DeckMetadataSchema = z.object({
  slideCount: z.number().min(0),
  estimatedDuration: z.number().positive().optional(), // in minutes
  language: z.string().optional(),
  tags: z.array(z.string()).optional(),
  category: z.string().optional(),
  difficulty: z.enum(['beginner', 'intermediate', 'advanced']).optional(),
});

export const DeckSchema = z.object({
  id: z.string(),
  title: z.string(),
  description: z.string().optional(),
  slides: z.array(SlideSchema),
  themeId: z.string().optional(),
  brandKitId: z.string().optional(),
  shareSettings: ShareSettingsSchema.optional(),
  exportHistory: z.array(ExportStatusSchema).optional(),
  metadata: DeckMetadataSchema.optional(),
  version: z.number().positive().default(1),
  createdAt: z.date().optional(),
  updatedAt: z.date().optional(),
});

// Outline Structure (for AI generation)
export const OutlineNodeSchema: z.ZodType<OutlineNode> = z.lazy(() => z.object({
  id: z.string(),
  title: z.string(),
  content: z.string().optional(),
  type: z.enum(['section', 'slide', 'bullet']),
  level: z.number().min(0),
  index: z.number().min(0),
  children: z.array(OutlineNodeSchema).optional(),
  speakerNotes: z.string().optional(),
  imagePrompt: z.string().optional(),
  estimatedDuration: z.number().positive().optional(),
  metadata: z.record(z.any()).optional(),
}));

export const OutlineStructureSchema = z.object({
  id: z.string(),
  title: z.string(),
  audience: z.string().optional(),
  tone: z.enum(['professional', 'casual', 'academic', 'creative']).optional(),
  language: z.string().default('en'),
  estimatedSlideCount: z.number().positive(),
  nodes: z.array(OutlineNodeSchema),
  generatedAt: z.date().optional(),
  sourceType: z.enum(['topic', 'document', 'upload']).optional(),
  sourceId: z.string().optional(),
});

// Export types
export type LayoutConfig = z.infer<typeof LayoutConfigSchema>;
export type DynamicBinding = z.infer<typeof DynamicBindingSchema>;
export type RefreshPolicy = z.infer<typeof RefreshPolicySchema>;
export type Slide = z.infer<typeof SlideSchema>;
export type Deck = z.infer<typeof DeckSchema>;
export type ShareSettings = z.infer<typeof ShareSettingsSchema>;
export type ExportStatus = z.infer<typeof ExportStatusSchema>;
export type DeckMetadata = z.infer<typeof DeckMetadataSchema>;
export type OutlineNode = z.infer<typeof OutlineNodeSchema>;
export type OutlineStructure = z.infer<typeof OutlineStructureSchema>;