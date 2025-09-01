import { v4 as uuidv4 } from 'uuid';
import { 
  Slide, 
  Layer, 
  Deck, 
  TextLayer, 
  ImageLayer, 
  ShapeLayer,
  Position,
  Dimensions 
} from '../types/deck.js';

/**
 * Create a new slide with default configuration
 */
export function createSlide(options: {
  title?: string;
  index?: number;
  layout?: Slide['layout'];
}): Slide {
  return {
    id: uuidv4(),
    index: options.index ?? 0,
    title: options.title,
    layout: options.layout ?? {
      type: 'grid',
      grid: {
        id: 'default',
        columns: 12,
        rows: 8,
        gap: { x: 8, y: 8 },
        areas: []
      }
    },
    layers: [],
    hidden: false,
    createdAt: new Date(),
    updatedAt: new Date(),
  };
}

/**
 * Create a new text layer
 */
export function createTextLayer(options: {
  text: string;
  position: Position;
  dimensions: Dimensions;
  style?: Partial<TextLayer['style']>;
}): TextLayer {
  return {
    id: uuidv4(),
    type: 'text',
    position: options.position,
    dimensions: options.dimensions,
    visible: true,
    locked: false,
    content: {
      text: options.text,
    },
    style: {
      typography: {
        fontFamily: 'Inter',
        fontSize: 16,
        fontWeight: 'normal',
        color: '#000000',
        textAlign: 'left',
      },
      ...options.style,
    },
  };
}

/**
 * Create a new image layer
 */
export function createImageLayer(options: {
  src: string;
  position: Position;
  dimensions: Dimensions;
  alt?: string;
}): ImageLayer {
  return {
    id: uuidv4(),
    type: 'image',
    position: options.position,
    dimensions: options.dimensions,
    visible: true,
    locked: false,
    content: {
      src: options.src,
      alt: options.alt,
    },
    style: {
      objectFit: 'cover',
    },
  };
}

/**
 * Create a new shape layer
 */
export function createShapeLayer(options: {
  shape: ShapeLayer['content']['shape'];
  position: Position;
  dimensions: Dimensions;
  fill?: string;
}): ShapeLayer {
  return {
    id: uuidv4(),
    type: 'shape',
    position: options.position,
    dimensions: options.dimensions,
    visible: true,
    locked: false,
    content: {
      shape: options.shape,
    },
    style: {
      fill: options.fill ?? '#000000',
    },
  };
}

/**
 * Create a new deck with default configuration
 */
export function createDeck(options: {
  title: string;
  description?: string;
}): Deck {
  return {
    id: uuidv4(),
    title: options.title,
    description: options.description,
    slides: [],
    version: 1,
    createdAt: new Date(),
    updatedAt: new Date(),
  };
}

/**
 * Add a layer to a slide
 */
export function addLayerToSlide(slide: Slide, layer: Layer): Slide {
  return {
    ...slide,
    layers: [...slide.layers, layer],
    updatedAt: new Date(),
  };
}

/**
 * Remove a layer from a slide
 */
export function removeLayerFromSlide(slide: Slide, layerId: string): Slide {
  return {
    ...slide,
    layers: slide.layers.filter(layer => layer.id !== layerId),
    updatedAt: new Date(),
  };
}

/**
 * Update a layer in a slide
 */
export function updateLayerInSlide(slide: Slide, layerId: string, updates: Partial<Layer>): Slide {
  return {
    ...slide,
    layers: slide.layers.map(layer => 
      layer.id === layerId 
        ? { ...layer, ...updates }
        : layer
    ),
    updatedAt: new Date(),
  };
}

/**
 * Add a slide to a deck
 */
export function addSlideToDecK(deck: Deck, slide: Slide): Deck {
  return {
    ...deck,
    slides: [...deck.slides, { ...slide, index: deck.slides.length }],
    metadata: {
      ...deck.metadata,
      slideCount: deck.slides.length + 1,
    },
    version: deck.version + 1,
    updatedAt: new Date(),
  };
}

/**
 * Remove a slide from a deck
 */
export function removeSlideFromDeck(deck: Deck, slideId: string): Deck {
  const filteredSlides = deck.slides.filter(slide => slide.id !== slideId);
  
  // Reindex remaining slides
  const reindexedSlides = filteredSlides.map((slide, index) => ({
    ...slide,
    index,
  }));

  return {
    ...deck,
    slides: reindexedSlides,
    metadata: {
      ...deck.metadata,
      slideCount: reindexedSlides.length,
    },
    version: deck.version + 1,
    updatedAt: new Date(),
  };
}

/**
 * Reorder slides in a deck
 */
export function reorderSlidesInDeck(deck: Deck, slideIds: string[]): Deck {
  const slideMap = new Map(deck.slides.map(slide => [slide.id, slide]));
  const reorderedSlides = slideIds
    .map(id => slideMap.get(id))
    .filter(Boolean)
    .map((slide, index) => ({ ...slide!, index }));

  return {
    ...deck,
    slides: reorderedSlides,
    version: deck.version + 1,
    updatedAt: new Date(),
  };
}