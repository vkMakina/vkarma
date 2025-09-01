import { z } from 'zod';
import { 
  PositionSchema, 
  DimensionsSchema, 
  TypographySchema, 
  BorderSchema, 
  ShadowSchema, 
  FillSchema,
  AnimationSchema 
} from './common.js';

// Base Layer Schema
export const BaseLayerSchema = z.object({
  id: z.string(),
  name: z.string().optional(),
  type: z.string(),
  position: PositionSchema,
  dimensions: DimensionsSchema,
  rotation: z.number().optional(),
  opacity: z.number().min(0).max(1).optional(),
  visible: z.boolean().default(true),
  locked: z.boolean().default(false),
  zIndex: z.number().optional(),
  animations: z.array(AnimationSchema).optional(),
  metadata: z.record(z.any()).optional(),
});

// Layer Style Schema
export const LayerStyleSchema = z.object({
  fill: FillSchema.optional(),
  border: BorderSchema.optional(),
  shadow: z.array(ShadowSchema).optional(),
  blur: z.number().min(0).optional(),
  transform: z.string().optional(), // CSS transform string
});

// Text Layer
export const TextContentSchema = z.object({
  text: z.string(),
  html: z.string().optional(), // Rich text HTML
  variables: z.record(z.string()).optional(), // Variable replacements
});

export const TextLayerSchema = BaseLayerSchema.extend({
  type: z.literal('text'),
  content: TextContentSchema,
  style: LayerStyleSchema.extend({
    typography: TypographySchema,
    textOverflow: z.enum(['clip', 'ellipsis', 'auto-resize']).optional(),
    verticalAlign: z.enum(['top', 'middle', 'bottom']).optional(),
  }),
});

// Image Layer
export const ImageContentSchema = z.object({
  src: z.string().url(),
  alt: z.string().optional(),
  crop: z.object({
    x: z.number(),
    y: z.number(),
    width: z.number(),
    height: z.number(),
  }).optional(),
  filters: z.record(z.any()).optional(), // CSS filters
});

export const ImageLayerSchema = BaseLayerSchema.extend({
  type: z.literal('image'),
  content: ImageContentSchema,
  style: LayerStyleSchema.extend({
    objectFit: z.enum(['contain', 'cover', 'fill', 'scale-down', 'none']).optional(),
    objectPosition: z.string().optional(),
  }),
});

// Shape Layer
export const ShapeContentSchema = z.object({
  shape: z.enum(['rectangle', 'circle', 'ellipse', 'triangle', 'polygon', 'star', 'arrow']),
  points: z.array(PositionSchema).optional(), // For polygons and custom shapes
  radius: z.number().optional(), // For rounded rectangles
});

export const ShapeLayerSchema = BaseLayerSchema.extend({
  type: z.literal('shape'),
  content: ShapeContentSchema,
  style: LayerStyleSchema,
});

// Chart Layer (Dynamic Element)
export const ChartDataPointSchema = z.object({
  x: z.union([z.string(), z.number()]),
  y: z.union([z.string(), z.number()]),
  label: z.string().optional(),
  color: z.string().optional(),
});

export const ChartDatasetSchema = z.object({
  name: z.string(),
  data: z.array(ChartDataPointSchema),
  color: z.string().optional(),
  type: z.enum(['line', 'bar', 'area', 'scatter']).optional(),
});

export const ChartContentSchema = z.object({
  chartType: z.enum(['line', 'bar', 'pie', 'doughnut', 'scatter', 'area', 'bubble']),
  datasets: z.array(ChartDatasetSchema),
  options: z.record(z.any()).optional(), // Chart.js options
  dynamicBinding: z.string().optional(), // Reference to dynamic binding
});

export const ChartLayerSchema = BaseLayerSchema.extend({
  type: z.literal('chart'),
  content: ChartContentSchema,
  style: LayerStyleSchema,
});

// Widget Layer (Interactive Element)
export const WidgetContentSchema = z.object({
  widgetType: z.enum(['countdown', 'poll', 'form', 'embed', 'kpi', 'timer']),
  config: z.record(z.any()), // Widget-specific configuration
  interactionType: z.enum(['click', 'hover', 'auto']).optional(),
  dynamicBinding: z.string().optional(),
});

export const WidgetLayerSchema = BaseLayerSchema.extend({
  type: z.literal('widget'),
  content: WidgetContentSchema,
  style: LayerStyleSchema,
});

// Union of all layer types
export const LayerSchema = z.discriminatedUnion('type', [
  TextLayerSchema,
  ImageLayerSchema,
  ShapeLayerSchema,
  ChartLayerSchema,
  WidgetLayerSchema,
]);

// Export types
export type BaseLayer = z.infer<typeof BaseLayerSchema>;
export type LayerStyle = z.infer<typeof LayerStyleSchema>;
export type TextLayer = z.infer<typeof TextLayerSchema>;
export type ImageLayer = z.infer<typeof ImageLayerSchema>;
export type ShapeLayer = z.infer<typeof ShapeLayerSchema>;
export type ChartLayer = z.infer<typeof ChartLayerSchema>;
export type WidgetLayer = z.infer<typeof WidgetLayerSchema>;
export type Layer = z.infer<typeof LayerSchema>;

export type TextContent = z.infer<typeof TextContentSchema>;
export type ImageContent = z.infer<typeof ImageContentSchema>;
export type ShapeContent = z.infer<typeof ShapeContentSchema>;
export type ChartContent = z.infer<typeof ChartContentSchema>;
export type WidgetContent = z.infer<typeof WidgetContentSchema>;