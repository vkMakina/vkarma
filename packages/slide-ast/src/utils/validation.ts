import { SlideSchema, DeckSchema, LayerSchema } from '../types/deck.js';
import type { Slide, Deck, Layer } from '../types/deck.js';

export interface ValidationError {
  path: string;
  message: string;
  code: string;
}

export interface ValidationResult {
  valid: boolean;
  errors: ValidationError[];
}

/**
 * Validate a slide object against the schema
 */
export function validateSlide(slide: unknown): ValidationResult {
  const result = SlideSchema.safeParse(slide);
  
  if (result.success) {
    return { valid: true, errors: [] };
  }

  const errors: ValidationError[] = result.error.issues.map(issue => ({
    path: issue.path.join('.'),
    message: issue.message,
    code: issue.code,
  }));

  return { valid: false, errors };
}

/**
 * Validate a deck object against the schema
 */
export function validateDeck(deck: unknown): ValidationResult {
  const result = DeckSchema.safeParse(deck);
  
  if (result.success) {
    return { valid: true, errors: [] };
  }

  const errors: ValidationError[] = result.error.issues.map(issue => ({
    path: issue.path.join('.'),
    message: issue.message,
    code: issue.code,
  }));

  return { valid: false, errors };
}

/**
 * Validate a layer object against the schema
 */
export function validateLayer(layer: unknown): ValidationResult {
  const result = LayerSchema.safeParse(layer);
  
  if (result.success) {
    return { valid: true, errors: [] };
  }

  const errors: ValidationError[] = result.error.issues.map(issue => ({
    path: issue.path.join('.'),
    message: issue.message,
    code: issue.code,
  }));

  return { valid: false, errors };
}

/**
 * Validate and sanitize user input for slide creation
 */
export function sanitizeSlideInput(input: any): Slide | null {
  const validation = validateSlide(input);
  
  if (!validation.valid) {
    console.warn('Slide validation failed:', validation.errors);
    return null;
  }

  return input as Slide;
}

/**
 * Validate deck structure consistency
 */
export function validateDeckConsistency(deck: Deck): ValidationResult {
  const errors: ValidationError[] = [];

  // Check slide index consistency
  const sortedSlides = [...deck.slides].sort((a, b) => a.index - b.index);
  sortedSlides.forEach((slide, expectedIndex) => {
    if (slide.index !== expectedIndex) {
      errors.push({
        path: `slides[${expectedIndex}].index`,
        message: `Slide index mismatch: expected ${expectedIndex}, got ${slide.index}`,
        code: 'index_mismatch',
      });
    }
  });

  // Check for duplicate slide IDs
  const slideIds = deck.slides.map(slide => slide.id);
  const uniqueSlideIds = new Set(slideIds);
  if (slideIds.length !== uniqueSlideIds.size) {
    errors.push({
      path: 'slides',
      message: 'Duplicate slide IDs found',
      code: 'duplicate_ids',
    });
  }

  // Check layer ID uniqueness within each slide
  deck.slides.forEach((slide, slideIndex) => {
    const layerIds = slide.layers.map(layer => layer.id);
    const uniqueLayerIds = new Set(layerIds);
    if (layerIds.length !== uniqueLayerIds.size) {
      errors.push({
        path: `slides[${slideIndex}].layers`,
        message: 'Duplicate layer IDs found in slide',
        code: 'duplicate_layer_ids',
      });
    }
  });

  return {
    valid: errors.length === 0,
    errors,
  };
}

/**
 * Check if deck contains any dynamic elements
 */
export function hasDynamicElements(deck: Deck): boolean {
  return deck.slides.some(slide => 
    slide.layers.some(layer => 
      (layer.type === 'chart' && layer.content.dynamicBinding) ||
      (layer.type === 'widget' && layer.content.dynamicBinding) ||
      slide.dynamicBindings && slide.dynamicBindings.length > 0
    )
  );
}

/**
 * Get all dynamic bindings used in a deck
 */
export function getDynamicBindings(deck: Deck): string[] {
  const bindings = new Set<string>();

  deck.slides.forEach(slide => {
    // Add slide-level bindings
    slide.dynamicBindings?.forEach(binding => bindings.add(binding.id));

    // Add layer-level bindings
    slide.layers.forEach(layer => {
      if (layer.type === 'chart' && layer.content.dynamicBinding) {
        bindings.add(layer.content.dynamicBinding);
      }
      if (layer.type === 'widget' && layer.content.dynamicBinding) {
        bindings.add(layer.content.dynamicBinding);
      }
    });
  });

  return Array.from(bindings);
}