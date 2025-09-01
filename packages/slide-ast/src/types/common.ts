import { z } from 'zod';

// Position and Dimensions
export const PositionSchema = z.object({
  x: z.number(),
  y: z.number(),
});

export const DimensionsSchema = z.object({
  width: z.number(),
  height: z.number(),
});

export const BoundsSchema = z.object({
  x: z.number(),
  y: z.number(),
  width: z.number(),
  height: z.number(),
});

// Colors and Styling
export const ColorSchema = z.union([
  z.string().regex(/^#[0-9A-Fa-f]{6}$/), // Hex color
  z.string().regex(/^rgb\(\d+,\s*\d+,\s*\d+\)$/), // RGB
  z.string().regex(/^rgba\(\d+,\s*\d+,\s*\d+,\s*[\d.]+\)$/), // RGBA
]);

export const GradientStopSchema = z.object({
  offset: z.number().min(0).max(1),
  color: ColorSchema,
});

export const GradientSchema = z.object({
  type: z.enum(['linear', 'radial']),
  stops: z.array(GradientStopSchema),
  angle: z.number().optional(), // For linear gradients
  center: PositionSchema.optional(), // For radial gradients
});

export const FillSchema = z.union([
  ColorSchema,
  GradientSchema,
]);

// Typography
export const TypographySchema = z.object({
  fontFamily: z.string(),
  fontSize: z.number().positive(),
  fontWeight: z.enum(['normal', 'bold', '100', '200', '300', '400', '500', '600', '700', '800', '900']),
  fontStyle: z.enum(['normal', 'italic']).optional(),
  lineHeight: z.number().positive().optional(),
  letterSpacing: z.number().optional(),
  textAlign: z.enum(['left', 'center', 'right', 'justify']).optional(),
  textDecoration: z.enum(['none', 'underline', 'line-through']).optional(),
  color: ColorSchema.optional(),
});

// Border and Shadow
export const BorderSchema = z.object({
  width: z.number().min(0),
  style: z.enum(['solid', 'dashed', 'dotted']),
  color: ColorSchema,
  radius: z.number().min(0).optional(),
});

export const ShadowSchema = z.object({
  offsetX: z.number(),
  offsetY: z.number(),
  blur: z.number().min(0),
  spread: z.number().optional(),
  color: ColorSchema,
  inset: z.boolean().optional(),
});

// Animation
export const AnimationEasingSchema = z.enum([
  'linear',
  'ease',
  'ease-in',
  'ease-out',
  'ease-in-out',
  'cubic-bezier',
]);

export const AnimationSchema = z.object({
  id: z.string(),
  type: z.enum(['fade', 'slide', 'scale', 'rotate', 'reveal']),
  duration: z.number().positive(),
  delay: z.number().min(0).optional(),
  easing: AnimationEasingSchema.optional(),
  direction: z.enum(['in', 'out']),
  properties: z.record(z.any()).optional(),
});

// Export types
export type Position = z.infer<typeof PositionSchema>;
export type Dimensions = z.infer<typeof DimensionsSchema>;
export type Bounds = z.infer<typeof BoundsSchema>;
export type Color = z.infer<typeof ColorSchema>;
export type Gradient = z.infer<typeof GradientSchema>;
export type Fill = z.infer<typeof FillSchema>;
export type Typography = z.infer<typeof TypographySchema>;
export type Border = z.infer<typeof BorderSchema>;
export type Shadow = z.infer<typeof ShadowSchema>;
export type Animation = z.infer<typeof AnimationSchema>;
export type AnimationEasing = z.infer<typeof AnimationEasingSchema>;