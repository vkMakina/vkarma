# AI Presentation SaaS with Live Dynamic Elements - Technical Design

## Overview

This document outlines the technical design for a multi-tenant AI-powered presentation SaaS platform that transforms documents and topics into professional slide decks with live dynamic elements. The platform provides AI-generated content, smart layouts, file conversion capabilities, and real-time interactive elements that remain live in delivered presentations.

### Key Differentiators
- **Dynamic Live Elements**: Charts with real-time data, live widgets, interactive components
- **Comprehensive File Support**: txt/docx/pdf/md/xmind/png/jpeg/pptx conversion
- **AI-Driven Design**: Automated outline generation, content creation, and layout optimization
- **Multi-Export Formats**: PPTX, PDF, mind-map with dynamic element degradation strategies

## Technology Stack & Dependencies

### Frontend Stack
- **Framework**: Next.js 14 with App Router
- **UI Library**: React 18 with TypeScript
- **Rich Text Editor**: TipTap/ProseMirror for slide content editing
- **Canvas Engine**: Fabric.js or Konva.js for slide stage manipulation
- **State Management**: Zustand for lightweight state management
- **Styling**: Tailwind CSS with custom design tokens
- **Real-time**: Socket.IO client for live collaboration

### Backend Stack
- **API Framework**: FastAPI (Python) or NestJS (Node.js)
- **Database**: PostgreSQL for primary data, Redis for caching and job queues
- **File Storage**: AWS S3/Google Cloud Storage with CDN
- **Message Queue**: Redis Bull/BullMQ for background job processing
- **Authentication**: JWT with OAuth2 (Google/Microsoft SSO)

### AI & Processing Layer
- **LLM Integration**: OpenAI GPT-4, Google Gemini via model router
- **Document Processing**: python-docx, PyPDF2, markdown parsers
- **File Conversion**: python-pptx for PPTX generation, WeasyPrint for PDF
- **Embeddings**: OpenAI text-embedding-ada-002 for content analysis

## Architecture

### System Architecture Overview

```mermaid
graph TB
    subgraph "Client Layer"
        WEB[Web App - Next.js]
        MOBILE[Mobile PWA]
    end
    
    subgraph "API Gateway"
        NGINX[NGINX/Load Balancer]
        API[FastAPI/NestJS Backend]
    end
    
    subgraph "Core Services"
        AUTH[Auth Service]
        INGEST[Ingestion Service]
        AI[AI Generation Service]
        TEMPLATE[Template Engine]
        EXPORT[Export Service]
        DYNAMIC[Dynamic Elements Service]
    end
    
    subgraph "Data Layer"
        POSTGRES[(PostgreSQL)]
        REDIS[(Redis Cache/Queue)]
        S3[(Object Storage)]
    end
    
    subgraph "External APIs"
        OPENAI[OpenAI/Gemini]
        SHEETS[Google Sheets API]
        STRIPE[Stripe Billing]
    end
    
    WEB --> NGINX
    MOBILE --> NGINX
    NGINX --> API
    API --> AUTH
    API --> INGEST
    API --> AI
    API --> TEMPLATE
    API --> EXPORT
    API --> DYNAMIC
    
    AUTH --> POSTGRES
    INGEST --> POSTGRES
    AI --> POSTGRES
    TEMPLATE --> POSTGRES
    EXPORT --> S3
    DYNAMIC --> REDIS
    
    AI --> OPENAI
    DYNAMIC --> SHEETS
    AUTH --> STRIPE
```

### Component Architecture

#### Frontend Component Hierarchy
```mermaid
graph TD
    APP[App Layout]
    APP --> AUTH[Auth Provider]
    APP --> WORKSPACE[Workspace Layout]
    
    WORKSPACE --> NAV[Navigation Sidebar]
    WORKSPACE --> MAIN[Main Content Area]
    
    MAIN --> EDITOR[Slide Editor]
    MAIN --> DASHBOARD[Project Dashboard]
    
    EDITOR --> CANVAS[Slide Canvas - Fabric.js]
    EDITOR --> SIDEBAR[Properties Sidebar]
    EDITOR --> TOOLBAR[Editor Toolbar]
    
    CANVAS --> SLIDE[Slide Component]
    SLIDE --> LAYER[Layer Components]
    LAYER --> TEXT[Text Layer]
    LAYER --> IMAGE[Image Layer]
    LAYER --> CHART[Dynamic Chart Layer]
    LAYER --> WIDGET[Interactive Widget Layer]
    
    SIDEBAR --> PROPS[Layer Properties]
    SIDEBAR --> THEMES[Theme Selector]
    SIDEBAR --> BINDINGS[Dynamic Bindings]
```

#### Slide AST Structure
```typescript
interface SlideAST {
  id: string;
  index: number;
  title?: string;
  layout: LayoutConfig;
  layers: Layer[];
  animations: Animation[];
  dynamicBindings: DynamicBinding[];
}

interface Layer {
  id: string;
  type: 'text' | 'image' | 'shape' | 'chart' | 'widget';
  position: Position;
  dimensions: Dimensions;
  style: LayerStyle;
  content: LayerContent;
  interactive?: InteractiveConfig;
}

interface DynamicBinding {
  id: string;
  name: string;
  sourceType: 'url' | 'sheets' | 'api' | 'variable';
  config: BindingConfig;
  refreshPolicy: RefreshPolicy;
  fallbackAsset?: string;
}
```

## API Endpoints Reference

### Authentication Endpoints
```typescript
POST /api/auth/login
POST /api/auth/logout
POST /api/auth/refresh
POST /api/auth/sso/google
POST /api/auth/sso/microsoft
GET  /api/auth/me
```

### Ingestion Endpoints
```typescript
POST /api/ingest/upload
Content-Type: multipart/form-data
Body: { file: File, options: IngestionOptions }
Response: { ingestId: string, status: 'processing' }

GET /api/ingest/{ingestId}/status
Response: { 
  status: 'processing' | 'completed' | 'failed',
  progress: number,
  extractedContent?: ExtractedContent 
}

POST /api/ingest/topic
Body: { topic: string, audience?: string, tone?: string }
Response: { ingestId: string }
```

### AI Generation Endpoints
```typescript
POST /api/ai/outline
Body: { 
  source: string | ingestId,
  audience?: string,
  tone?: string,
  slideCount?: number,
  language?: string 
}
Response: { outline: OutlineStructure }

POST /api/ai/slides
Body: { 
  outline: OutlineStructure,
  templateId?: string,
  brandKitId?: string 
}
Response: { deckId: string, jobId: string }

POST /api/ai/rewrite-slide
Body: { 
  deckId: string,
  slideId: string,
  instruction: string 
}
Response: { jobId: string }
```

### Dynamic Elements Endpoints
```typescript
POST /api/decks/{deckId}/bindings
Body: DynamicBindingConfig
Response: { bindingId: string }

GET /api/bindings/{bindingId}/preview
Response: { data: any, lastUpdated: timestamp }

GET /api/runtime/decks/{deckId}.json
Headers: { Authorization: 'Bearer shareToken' }
Response: { slideData: any[], bindings: DynamicBinding[] }
```

### Export Endpoints
```typescript
POST /api/decks/{deckId}/export
Body: { 
  format: 'pptx' | 'pdf' | 'mindmap',
  options: ExportOptions 
}
Response: { jobId: string }

GET /api/exports/{jobId}/status
Response: { 
  status: 'processing' | 'completed' | 'failed',
  downloadUrl?: string 
}
```

## Data Models & ORM Mapping

### Core Entity Models

```typescript
// Organization & User Management
interface Organization {
  id: string;
  name: string;
  plan: 'free' | 'pro' | 'enterprise';
  billingId?: string;
  settings: OrganizationSettings;
  createdAt: Date;
  updatedAt: Date;
}

interface User {
  id: string;
  organizationId: string;
  email: string;
  name: string;
  role: 'owner' | 'admin' | 'member';
  avatar?: string;
  preferences: UserPreferences;
  lastActiveAt: Date;
}

// Project & Deck Management
interface Project {
  id: string;
  organizationId: string;
  title: string;
  description?: string;
  ownerId: string;
  sharedWith: ProjectShare[];
  createdAt: Date;
}

interface Deck {
  id: string;
  projectId: string;
  title: string;
  themeId?: string;
  brandKitId?: string;
  outlineJson: OutlineStructure;
  slideAstJson: SlideAST[];
  shareSettings: ShareSettings;
  exportStatus: ExportStatus[];
  version: number;
  createdAt: Date;
  updatedAt: Date;
}

// Template & Styling
interface Template {
  id: string;
  name: string;
  category: string;
  tokensJson: DesignTokens;
  layoutDsl: LayoutDefinition;
  previewImageUrl: string;
  isPublic: boolean;
}

interface BrandKit {
  id: string;
  organizationId: string;
  name: string;
  colors: ColorPalette;
  typography: TypographyConfig;
  logoUrl?: string;
  spacing: SpacingScale;
}

// Dynamic Elements
interface DynamicBinding {
  id: string;
  deckId: string;
  name: string;
  sourceType: 'url' | 'sheets' | 'api' | 'variable';
  configJson: BindingConfig;
  refreshPolicy: RefreshPolicy;
  lastFetchedAt?: Date;
  errorCount: number;
}

// Usage & Billing
interface Usage {
  id: string;
  organizationId: string;
  userId: string;
  period: string; // YYYY-MM
  tokensUsed: number;
  slidesGenerated: number;
  exportsCreated: number;
  storageUsed: number;
}

interface Job {
  id: string;
  type: 'outline_generation' | 'slide_generation' | 'export' | 'rewrite';
  status: 'pending' | 'processing' | 'completed' | 'failed';
  payload: JobPayload;
  costTokens?: number;
  error?: string;
  createdAt: Date;
  completedAt?: Date;
}
```

### Database Schema (PostgreSQL)

```sql
-- Organizations and Users
CREATE TABLE organizations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR NOT NULL,
  plan VARCHAR NOT NULL DEFAULT 'free',
  billing_id VARCHAR,
  settings JSONB DEFAULT '{}',
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  email VARCHAR UNIQUE NOT NULL,
  name VARCHAR NOT NULL,
  role VARCHAR NOT NULL DEFAULT 'member',
  avatar VARCHAR,
  preferences JSONB DEFAULT '{}',
  last_active_at TIMESTAMP DEFAULT NOW(),
  created_at TIMESTAMP DEFAULT NOW()
);

-- Projects and Decks
CREATE TABLE projects (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  title VARCHAR NOT NULL,
  description TEXT,
  owner_id UUID NOT NULL REFERENCES users(id),
  shared_with JSONB DEFAULT '[]',
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE decks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  title VARCHAR NOT NULL,
  theme_id UUID,
  brand_kit_id UUID,
  outline_json JSONB,
  slide_ast_json JSONB,
  share_settings JSONB DEFAULT '{}',
  export_status JSONB DEFAULT '[]',
  version INTEGER DEFAULT 1,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- Templates and Branding
CREATE TABLE templates (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR NOT NULL,
  category VARCHAR NOT NULL,
  tokens_json JSONB NOT NULL,
  layout_dsl JSONB NOT NULL,
  preview_image_url VARCHAR,
  is_public BOOLEAN DEFAULT true,
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE brand_kits (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  name VARCHAR NOT NULL,
  colors JSONB NOT NULL,
  typography JSONB NOT NULL,
  logo_url VARCHAR,
  spacing JSONB NOT NULL,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Dynamic Elements
CREATE TABLE dynamic_bindings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  deck_id UUID NOT NULL REFERENCES decks(id) ON DELETE CASCADE,
  name VARCHAR NOT NULL,
  source_type VARCHAR NOT NULL,
  config_json JSONB NOT NULL,
  refresh_policy JSONB NOT NULL,
  last_fetched_at TIMESTAMP,
  error_count INTEGER DEFAULT 0,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Jobs and Usage Tracking
CREATE TABLE jobs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  type VARCHAR NOT NULL,
  status VARCHAR NOT NULL DEFAULT 'pending',
  payload JSONB NOT NULL,
  cost_tokens INTEGER,
  error TEXT,
  created_at TIMESTAMP DEFAULT NOW(),
  completed_at TIMESTAMP
);

CREATE TABLE usage (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES users(id),
  period VARCHAR NOT NULL,
  tokens_used INTEGER DEFAULT 0,
  slides_generated INTEGER DEFAULT 0,
  exports_created INTEGER DEFAULT 0,
  storage_used BIGINT DEFAULT 0,
  UNIQUE(organization_id, user_id, period)
);

-- Comments and Collaboration
CREATE TABLE comments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  deck_id UUID NOT NULL REFERENCES decks(id) ON DELETE CASCADE,
  slide_id VARCHAR,
  author_id UUID NOT NULL REFERENCES users(id),
  body TEXT NOT NULL,
  range_json JSONB,
  created_at TIMESTAMP DEFAULT NOW()
);
```

## Business Logic Layer

### AI Generation Service Architecture

```mermaid
graph TD
    INPUT[User Input/Document] --> INGEST[Ingestion Pipeline]
    
    INGEST --> EXTRACT[Content Extraction]
    EXTRACT --> TXT[Text Extraction]
    EXTRACT --> IMG[Image Analysis]
    EXTRACT --> STRUCT[Structure Detection]
    
    TXT --> CHUNK[Content Chunking]
    IMG --> VISION[Vision API Analysis]
    STRUCT --> OUTLINE[Outline Generation]
    
    CHUNK --> EMBED[Embedding Generation]
    VISION --> CONTEXT[Context Enhancement]
    
    EMBED --> AI_OUTLINE[AI Outline Service]
    CONTEXT --> AI_OUTLINE
    OUTLINE --> AI_OUTLINE
    
    AI_OUTLINE --> VALIDATE[Outline Validation]
    VALIDATE --> SLIDES[Slide Generation]
    
    SLIDES --> LAYOUT[Layout Engine]
    LAYOUT --> TEMPLATE[Template Application]
    TEMPLATE --> AST[Slide AST Generation]
```

### Template Engine & Layout System

```typescript
interface LayoutEngine {
  applyTemplate(slideContent: SlideContent, template: Template): SlideAST;
  optimizeLayout(slide: SlideAST): SlideAST;
  validateConstraints(slide: SlideAST): ValidationResult;
}

interface TemplateConfig {
  grids: GridDefinition[];
  slots: SlotDefinition[];
  constraints: LayoutConstraint[];
  tokens: DesignTokens;
}

interface GridDefinition {
  id: string;
  columns: number;
  rows: number;
  gutters: Spacing;
  areas: GridArea[];
}

interface SlotDefinition {
  id: string;
  type: 'title' | 'content' | 'image' | 'chart';
  gridArea: string;
  constraints: SlotConstraints;
}
```

### Dynamic Elements Runtime

```typescript
class DynamicElementsService {
  async fetchBinding(binding: DynamicBinding): Promise<any> {
    switch (binding.sourceType) {
      case 'url':
        return this.fetchUrlData(binding.config);
      case 'sheets':
        return this.fetchSheetsData(binding.config);
      case 'api':
        return this.fetchApiData(binding.config);
      case 'variable':
        return this.resolveVariable(binding.config);
    }
  }

  async refreshBindings(deckId: string): Promise<void> {
    const bindings = await this.getActiveBindings(deckId);
    const refreshPromises = bindings.map(binding => 
      this.refreshBinding(binding)
    );
    await Promise.allSettled(refreshPromises);
  }

  generateFallbackSnapshot(binding: DynamicBinding): Promise<string> {
    // Generate static image/data snapshot for exports
  }
}
```

## Middleware & Interceptors

### Authentication Middleware
```typescript
async function authMiddleware(req: Request, res: Response, next: NextFunction) {
  const token = req.headers.authorization?.replace('Bearer ', '');
  
  if (!token) {
    return res.status(401).json({ error: 'Authentication required' });
  }

  try {
    const decoded = jwt.verify(token, JWT_SECRET) as JWTPayload;
    const user = await getUserById(decoded.userId);
    
    if (!user) {
      return res.status(401).json({ error: 'Invalid token' });
    }

    req.user = user;
    req.organization = await getOrganization(user.organizationId);
    next();
  } catch (error) {
    return res.status(401).json({ error: 'Invalid token' });
  }
}
```

### Rate Limiting & Usage Control
```typescript
class UsageLimitMiddleware {
  async checkLimits(req: Request, res: Response, next: NextFunction) {
    const { organization, user } = req;
    const currentUsage = await this.getCurrentUsage(organization.id);
    const limits = this.getPlanLimits(organization.plan);

    if (this.exceedsLimits(currentUsage, limits)) {
      return res.status(429).json({ 
        error: 'Usage limit exceeded',
        upgrade: 'Consider upgrading your plan'
      });
    }

    next();
  }
}
```

### Error Handling & Logging
```typescript
function errorHandler(error: Error, req: Request, res: Response, next: NextFunction) {
  const errorId = generateErrorId();
  
  logger.error('API Error', {
    errorId,
    error: error.message,
    stack: error.stack,
    request: {
      method: req.method,
      url: req.url,
      userId: req.user?.id,
      organizationId: req.organization?.id
    }
  });

  if (error instanceof ValidationError) {
    return res.status(400).json({
      error: 'Validation failed',
      details: error.details,
      errorId
    });
  }

  if (error instanceof UsageLimitError) {
    return res.status(429).json({
      error: 'Usage limit exceeded',
      upgrade: error.upgradeMessage,
      errorId
    });
  }

  return res.status(500).json({
    error: 'Internal server error',
    errorId
  });
}
```

## Testing Strategy

### Unit Testing Framework
```typescript
// Template Engine Tests
describe('LayoutEngine', () => {
  test('should apply template correctly', async () => {
    const content = createMockSlideContent();
    const template = createMockTemplate();
    
    const result = layoutEngine.applyTemplate(content, template);
    
    expect(result.layers).toHaveLength(3);
    expect(result.layout.grid.columns).toBe(12);
  });

  test('should optimize layout for content overflow', async () => {
    const slide = createOverflowSlide();
    
    const optimized = layoutEngine.optimizeLayout(slide);
    
    expect(optimized.layers[0].dimensions.height).toBeLessThan(
      slide.layers[0].dimensions.height
    );
  });
});

// Dynamic Elements Tests
describe('DynamicElementsService', () => {
  test('should fetch Google Sheets data', async () => {
    const binding = createSheetsBinding();
    
    const data = await dynamicService.fetchBinding(binding);
    
    expect(data).toHaveProperty('rows');
    expect(data.rows).toBeInstanceOf(Array);
  });

  test('should handle API failures gracefully', async () => {
    const binding = createFailingApiBinding();
    
    const result = await dynamicService.fetchBinding(binding);
    
    expect(result).toHaveProperty('error');
    expect(result.fallback).toBeDefined();
  });
});
```

### Integration Testing
```typescript
describe('AI Generation Flow', () => {
  test('should generate deck from PDF upload', async () => {
    const file = createMockPdf();
    
    // Upload file
    const uploadResponse = await request(app)
      .post('/api/ingest/upload')
      .attach('file', file)
      .expect(200);

    // Wait for processing
    await waitForCompletion(uploadResponse.body.ingestId);

    // Generate outline
    const outlineResponse = await request(app)
      .post('/api/ai/outline')
      .send({ source: uploadResponse.body.ingestId })
      .expect(200);

    // Generate slides
    const slidesResponse = await request(app)
      .post('/api/ai/slides')
      .send({ outline: outlineResponse.body.outline })
      .expect(200);

    expect(slidesResponse.body.deckId).toBeDefined();
  });
});
```

### End-to-End Testing
```typescript
// Cypress/Playwright E2E Tests
describe('Presentation Creation Flow', () => {
  test('should create presentation from topic', async () => {
    await page.goto('/dashboard');
    
    // Start new presentation
    await page.click('[data-testid="new-presentation"]');
    await page.fill('[data-testid="topic-input"]', 'AI in Healthcare');
    await page.click('[data-testid="generate-button"]');
    
    // Wait for generation
    await page.waitForSelector('[data-testid="slide-editor"]');
    
    // Verify slides created
    const slides = await page.locator('[data-testid="slide-thumbnail"]').count();
    expect(slides).toBeGreaterThan(5);
    
    // Test dynamic element
    await page.click('[data-testid="add-chart"]');
    await page.fill('[data-testid="data-url"]', 'https://api.example.com/data');
    await page.click('[data-testid="create-chart"]');
    
    // Verify chart appears
    await expect(page.locator('[data-testid="dynamic-chart"]')).toBeVisible();
  });
});
```