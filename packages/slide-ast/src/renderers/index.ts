/**
 * Renderers for converting Slide AST to various output formats
 */

import { Slide, Layer, Deck } from '../types/index.js';

export interface RendererOptions {
  width?: number;
  height?: number;
  theme?: string;
  [key: string]: any;
}

export abstract class BaseRenderer {
  protected options: RendererOptions;

  constructor(options: RendererOptions = {}) {
    this.options = options;
  }

  abstract renderSlide(slide: Slide): Promise<string>;
  
  async renderDeck(deck: Deck): Promise<string[]> {
    const renderedSlides: string[] = [];
    
    for (const slide of deck.slides) {
      const rendered = await this.renderSlide(slide);
      renderedSlides.push(rendered);
    }
    
    return renderedSlides;
  }

  protected parsePosition(position: { x: number; y: number }): [number, number] {
    return [position.x, position.y];
  }

  protected parseDimensions(dimensions: { width: number; height: number }): [number, number] {
    return [dimensions.width, dimensions.height];
  }
}

export class WebRenderer extends BaseRenderer {
  async renderSlide(slide: Slide): Promise<string> {
    const slideId = slide.id;
    const layers = slide.layers || [];
    
    let html = `<div class="slide" id="slide-${slideId}" data-slide-id="${slideId}">`;
    
    // Render layers
    for (const layer of layers) {
      html += this.renderLayerHTML(layer);
    }
    
    html += '</div>';
    return html;
  }

  private renderLayerHTML(layer: Layer): string {
    const layerId = layer.id;
    const position = layer.position;
    const dimensions = layer.dimensions;
    
    const styles: string[] = [
      'position: absolute',
      `left: ${position.x}px`,
      `top: ${position.y}px`,
      `width: ${dimensions.width}px`,
      `height: ${dimensions.height}px`
    ];

    if (layer.type === 'text') {
      const typography = layer.style?.typography;
      if (typography?.fontFamily) styles.push(`font-family: ${typography.fontFamily}`);
      if (typography?.fontSize) styles.push(`font-size: ${typography.fontSize}px`);
      if (typography?.color) styles.push(`color: ${typography.color}`);
      
      const text = layer.content.text || '';
      return `<div class="layer layer-text" id="${layerId}" style="${styles.join('; ')}">${text}</div>`;
    }
    
    if (layer.type === 'image') {
      const src = layer.content.src || '';
      const alt = layer.content.alt || '';
      return `<img class="layer layer-image" id="${layerId}" src="${src}" alt="${alt}" style="${styles.join('; ')}" />`;
    }

    return `<div class="layer" id="${layerId}" style="${styles.join('; ')}"></div>`;
  }
}

export class SVGRenderer extends BaseRenderer {
  async renderSlide(slide: Slide): Promise<string> {
    const width = this.options.width || 800;
    const height = this.options.height || 600;
    const slideId = slide.id;
    
    let svg = `<svg id="slide-${slideId}" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" xmlns="http://www.w3.org/2000/svg">`;
    svg += `<rect width="${width}" height="${height}" fill="white" />`;
    
    for (const layer of slide.layers || []) {
      svg += this.renderLayerSVG(layer);
    }
    
    svg += '</svg>';
    return svg;
  }

  private renderLayerSVG(layer: Layer): string {
    const [x, y] = this.parsePosition(layer.position);
    const [width, height] = this.parseDimensions(layer.dimensions);
    
    if (layer.type === 'text') {
      const text = layer.content.text || '';
      const fontSize = layer.style?.typography?.fontSize || 16;
      const fill = layer.style?.typography?.color || '#000000';
      
      return `<text x="${x}" y="${y + fontSize}" font-size="${fontSize}" fill="${fill}">${text}</text>`;
    }
    
    if (layer.type === 'image') {
      const src = layer.content.src || '';
      return `<image x="${x}" y="${y}" width="${width}" height="${height}" href="${src}" />`;
    }

    return `<rect x="${x}" y="${y}" width="${width}" height="${height}" fill="#f0f0f0" stroke="#ccc" />`;
  }
}

export class RendererFactory {
  static createRenderer(format: string, options: RendererOptions = {}): BaseRenderer {
    switch (format.toLowerCase()) {
      case 'html':
      case 'web':
        return new WebRenderer(options);
      case 'svg':
        return new SVGRenderer(options);
      default:
        throw new Error(`Unsupported renderer format: ${format}`);
    }
  }

  static getSupportedFormats(): string[] {
    return ['html', 'web', 'svg'];
  }
}

export default RendererFactory;