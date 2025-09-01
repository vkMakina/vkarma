# VKarma - AI Presentation SaaS

A multi-tenant SaaS platform that transforms documents and topics into professional slide decks with live dynamic elements.

## Features

- 🤖 AI-powered outline and slide generation
- 📄 Multi-format file ingestion (txt/docx/pdf/md/xmind/png/jpeg/pptx)
- 🎨 Smart layouts and template system
- 📊 Live dynamic elements (charts, widgets, real-time data)
- 🔄 Export to PPTX, PDF, and mind-maps
- 🤝 Real-time collaboration
- 🔐 Enterprise-grade security and multi-tenancy

## Tech Stack

### Frontend
- Next.js 14 with App Router
- React 18 + TypeScript
- Tailwind CSS
- Fabric.js (slide canvas)
- TipTap (rich text editor)
- Zustand (state management)

### Backend
- FastAPI (Python)
- PostgreSQL + Redis
- SQLAlchemy + Alembic
- Celery (background jobs)
- JWT + OAuth2 authentication

### AI & Processing
- OpenAI GPT-4 / Google Gemini
- Document processing pipelines
- Real-time data integration

## Project Structure

```
vkarma/
├── apps/
│   ├── web/           # Next.js frontend
│   ├── api/           # FastAPI backend
│   └── admin/         # Admin panel
├── packages/
│   ├── slide-ast/     # Slide representation library
│   ├── template-dsl/  # Template definition system
│   ├── ui/            # Shared UI components
│   └── shared/        # Common utilities
└── scripts/           # Database and deployment scripts
```

## Quick Start

1. **Prerequisites**
   ```bash
   node >= 18.0.0
   python >= 3.11
   pnpm >= 8.0.0
   docker & docker-compose
   ```

2. **Setup Development Environment**
   ```bash
   # Clone and setup
   git clone <repo>
   cd vkarma
   
   # Start Docker services (PostgreSQL, Redis, MinIO, etc.)
   # On Unix/Linux/macOS:
   chmod +x scripts/setup-dev.sh
   ./scripts/setup-dev.sh
   
   # On Windows:
   scripts\setup-dev.bat
   
   # Install dependencies
   pnpm install
   
   # Setup database (run migrations)
   cd apps/api
   alembic upgrade head
   cd ../..
   
   # Start development servers
   pnpm dev
   ```

3. **Access Services**
   - Frontend: http://localhost:3000
   - API: http://localhost:8000
   - Admin: http://localhost:3001
   - Mailpit: http://localhost:8025
   - MinIO Console: http://localhost:9001

## Environment Variables

Copy `.env.example` to `.env.local` and configure:

```bash
# Database
DATABASE_URL=postgresql://vkarma:vkarma123@localhost:5432/vkarma
REDIS_URL=redis://localhost:6379

# AI Services
OPENAI_API_KEY=your_openai_key
GOOGLE_AI_API_KEY=your_google_ai_key

# Authentication
JWT_SECRET=your_jwt_secret
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret

# Storage
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin123

# Billing
STRIPE_SECRET_KEY=your_stripe_secret
STRIPE_WEBHOOK_SECRET=your_webhook_secret
```

## Development

### Running Tests
```bash
pnpm test              # All tests
pnpm test:unit         # Unit tests only
pnpm test:integration  # Integration tests
pnpm test:e2e          # End-to-end tests
```

### Database Operations
```bash
pnpm db:migrate        # Run migrations
pnpm db:seed           # Seed with sample data
pnpm db:reset          # Reset database
```

### Code Quality
```bash
pnpm lint              # Lint all packages
pnpm type-check        # TypeScript checking
pnpm format            # Format code
```

## Architecture

The application follows a microservices architecture with:

- **Monorepo Structure**: Shared packages and multiple applications
- **Event-Driven**: Background job processing with Redis/Celery
- **Multi-Tenant**: Organization-based data isolation
- **Real-Time**: WebSocket support for collaboration
- **Scalable**: Horizontal scaling for API and workers

## Key Differentiators

1. **Live Dynamic Elements**: Unlike static presentations, our decks can contain live charts, real-time data, and interactive widgets
2. **Comprehensive File Support**: Advanced parsing for multiple document formats including XMind mind maps
3. **AI-First Design**: Intelligent outline generation and content optimization
4. **Enterprise Ready**: Multi-tenancy, SSO, audit logs, and compliance features

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

Commercial License - All rights reserved.

## Support

For support and questions:
- Documentation: [docs.vkarma.ai](https://docs.vkarma.ai)
- Support: support@vkarma.ai
- Status: [status.vkarma.ai](https://status.vkarma.ai)