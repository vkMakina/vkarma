import type { Slide, Deck, Layer } from '../types/deck.js';

export interface RenderOptions {
  includeHidden?: boolean;
  staticMode?: boolean; // Render dynamic elements as static
  theme?: string;
  scale?: number;
}

/**
 * Render a slide to HTML
 */
export function renderSlideToHTML(slide: Slide, options: RenderOptions = {}): string {
  if (!options.includeHidden && slide.hidden) {
    return '';
  }

  const { scale = 1 } = options;
  const layers = slide.layers
    .filter(layer => options.includeHidden || layer.visible)
    .sort((a, b) => (a.zIndex || 0) - (b.zIndex || 0));

  const layerHTML = layers.map(layer => renderLayerToHTML(layer, options)).join('\n');

  return `
    <div class="slide" data-slide-id="${slide.id}" style="
      position: relative;
      width: ${800 * scale}px;
      height: ${600 * scale}px;
      background: ${slide.layout.backgroundColor || '#ffffff'};
      transform: scale(${scale});
    ">
      ${layerHTML}
    </div>
  `;
}

/**
 * Render a layer to HTML
 */
export function renderLayerToHTML(layer: Layer, options: RenderOptions = {}): string {
  const baseStyle = `
    position: absolute;
    left: ${layer.position.x}px;
    top: ${layer.position.y}px;
    width: ${layer.dimensions.width}px;
    height: ${layer.dimensions.height}px;
    opacity: ${layer.opacity || 1};
    transform: rotate(${layer.rotation || 0}deg);
    z-index: ${layer.zIndex || 0};
  `;

  switch (layer.type) {
    case 'text':
      return renderTextLayer(layer, baseStyle, options);
    case 'image':
      return renderImageLayer(layer, baseStyle, options);
    case 'shape':
      return renderShapeLayer(layer, baseStyle, options);
    case 'chart':
      return renderChartLayer(layer, baseStyle, options);
    case 'widget':
      return renderWidgetLayer(layer, baseStyle, options);
    default:
      return `<div style="${baseStyle}">Unknown layer type</div>`;
  }
}

function renderTextLayer(layer: Layer, baseStyle: string, options: RenderOptions): string {
  if (layer.type !== 'text') return '';

  const { content, style } = layer;
  const typography = style.typography!;

  const textStyle = `
    font-family: ${typography.fontFamily};
    font-size: ${typography.fontSize}px;
    font-weight: ${typography.fontWeight};
    font-style: ${typography.fontStyle || 'normal'};
    color: ${typography.color || '#000000'};
    text-align: ${typography.textAlign || 'left'};
    line-height: ${typography.lineHeight || 1.4};
    letter-spacing: ${typography.letterSpacing || 0}px;
    text-decoration: ${typography.textDecoration || 'none'};
  `;

  const text = content.html || content.text.replace(/\n/g, '<br>');

  return `
    <div class="text-layer" data-layer-id="${layer.id}" style="${baseStyle} ${textStyle}">
      ${text}
    </div>
  `;
}

function renderImageLayer(layer: Layer, baseStyle: string, options: RenderOptions): string {
  if (layer.type !== 'image') return '';

  const { content, style } = layer;

  const imageStyle = `
    object-fit: ${style.objectFit || 'cover'};
    object-position: ${style.objectPosition || 'center'};
    width: 100%;
    height: 100%;
  `;

  return `
    <div class="image-layer" data-layer-id="${layer.id}" style="${baseStyle}">
      <img src="${content.src}" alt="${content.alt || ''}" style="${imageStyle}" />
    </div>
  `;
}

function renderShapeLayer(layer: Layer, baseStyle: string, options: RenderOptions): string {
  if (layer.type !== 'shape') return '';

  const { content, style } = layer;
  
  let shapeHTML = '';
  const fill = style.fill || '#000000';
  const border = style.border;

  const shapeStyle = `
    width: 100%;
    height: 100%;
    background: ${typeof fill === 'string' ? fill : 'transparent'};
    ${border ? `border: ${border.width}px ${border.style} ${border.color};` : ''}
    ${border?.radius ? `border-radius: ${border.radius}px;` : ''}
  `;

  switch (content.shape) {
    case 'rectangle':
      shapeHTML = `<div style="${shapeStyle}"></div>`;
      break;
    case 'circle':
      shapeHTML = `<div style="${shapeStyle} border-radius: 50%;"></div>`;
      break;
    default:
      shapeHTML = `<div style="${shapeStyle}"></div>`;
  }

  return `
    <div class="shape-layer" data-layer-id="${layer.id}" style="${baseStyle}">
      ${shapeHTML}
    </div>
  `;
}

function renderChartLayer(layer: Layer, baseStyle: string, options: RenderOptions): string {
  if (layer.type !== 'chart') return '';

  const { content } = layer;

  if (options.staticMode) {
    return `
      <div class="chart-layer-static" data-layer-id="${layer.id}" style="${baseStyle}">
        <div style="
          width: 100%;
          height: 100%;
          background: #f5f5f5;
          display: flex;
          align-items: center;
          justify-content: center;
          border: 1px dashed #ccc;
        ">
          Chart (${content.chartType})
        </div>
      </div>
    `;
  }

  return `
    <div class="chart-layer" data-layer-id="${layer.id}" data-chart-type="${content.chartType}" style="${baseStyle}">
      <canvas id="chart-${layer.id}" width="${layer.dimensions.width}" height="${layer.dimensions.height}"></canvas>
    </div>
  `;
}

function renderWidgetLayer(layer: Layer, baseStyle: string, options: RenderOptions): string {
  if (layer.type !== 'widget') return '';

  const { content } = layer;

  if (options.staticMode) {
    return `
      <div class="widget-layer-static" data-layer-id="${layer.id}" style="${baseStyle}">
        <div style="
          width: 100%;
          height: 100%;
          background: #f0f8ff;
          display: flex;
          align-items: center;
          justify-content: center;
          border: 1px dashed #87ceeb;
        ">
          Widget (${content.widgetType})
        </div>
      </div>
    `;
  }

  return `
    <div class="widget-layer" data-layer-id="${layer.id}" data-widget-type="${content.widgetType}" style="${baseStyle}">
      <!-- Widget content will be loaded dynamically -->
    </div>
  `;
}

/**
 * Render entire deck to HTML
 */
export function renderToHTML(deck: Deck, options: RenderOptions = {}): string {
  const slides = deck.slides
    .filter(slide => options.includeHidden || !slide.hidden)
    .sort((a, b) => a.index - b.index);

  const slidesHTML = slides.map(slide => renderSlideToHTML(slide, options)).join('\n');

  return `
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <title>${deck.title}</title>
      <style>
        body { margin: 0; padding: 20px; font-family: Inter, sans-serif; }
        .deck { display: flex; flex-direction: column; gap: 20px; }
        .slide { border: 1px solid #ddd; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
      </style>
    </head>
    <body>
      <div class="deck" data-deck-id="${deck.id}">
        ${slidesHTML}
      </div>
    </body>
    </html>
  `;
}

/**
 * Render deck to JSON (for API responses)
 */
export function renderToJSON(deck: Deck, options: RenderOptions = {}): object {
  const slides = deck.slides
    .filter(slide => options.includeHidden || !slide.hidden)
    .sort((a, b) => a.index - b.index);

  return {
    id: deck.id,
    title: deck.title,
    description: deck.description,
    metadata: deck.metadata,
    shareSettings: deck.shareSettings,
    slides: slides.map(slide => ({
      id: slide.id,
      index: slide.index,
      title: slide.title,
      notes: slide.notes,
      layout: slide.layout,
      layers: slide.layers.filter(layer => options.includeHidden || layer.visible),
      animations: slide.animations,
      dynamicBindings: options.staticMode ? undefined : slide.dynamicBindings,
    })),
    version: deck.version,
    createdAt: deck.createdAt,
    updatedAt: deck.updatedAt,
  };
}