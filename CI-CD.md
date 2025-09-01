# VKarma CI/CD Pipeline Documentation

This document describes the comprehensive CI/CD pipeline for VKarma, built with GitHub Actions.

## Overview

The CI/CD pipeline provides:

- **Automated Testing**: Unit, integration, and E2E tests
- **Code Quality**: Linting, formatting, security scanning
- **Build & Deploy**: Docker images and Kubernetes deployment
- **Database Operations**: Migrations, backups, and seed data
- **Performance Monitoring**: Lighthouse audits and load testing

## Pipeline Architecture

```mermaid
graph TB
    A[Code Push] --> B[Quality Checks]
    B --> C[Tests]
    C --> D[Security Scan]
    D --> E[Build Images]
    E --> F{Branch?}
    F -->|develop| G[Deploy Staging]
    F -->|main| H[Deploy Production]
    G --> I[Smoke Tests]
    H --> J[Production Tests]
    I --> K[Notify Slack]
    J --> K
```

## Workflows

### 1. Main CI/CD Pipeline (`.github/workflows/ci-cd.yml`)

**Triggers:**
- Push to `main` or `develop` branches
- Pull requests to `main` or `develop`

**Jobs:**
1. **Test Matrix**: Runs tests for backend, frontend, and packages
2. **Security Scan**: Trivy vulnerability scanner and dependency audit
3. **Build**: Creates Docker images and pushes to registry
4. **Deploy Staging**: Deploys to staging environment (develop branch)
5. **Deploy Production**: Blue-green deployment to production (main branch)
6. **Database Migrations**: Runs Alembic migrations for production

**Key Features:**
- Parallel test execution for faster feedback
- Comprehensive security scanning
- Blue-green deployment strategy
- Automatic rollback on failure
- Slack notifications

### 2. Release Pipeline (`.github/workflows/release.yml`)

**Triggers:**
- Git tags matching `v*.*.*` pattern

**Process:**
1. Creates GitHub release with changelog
2. Builds release-tagged Docker images
3. Deploys to production
4. Updates release notes with deployment status

### 3. Code Quality (`.github/workflows/quality.yml`)

**Checks:**
- ESLint and Prettier for JavaScript/TypeScript
- Black, isort, flake8, mypy for Python
- SonarCloud analysis
- Dependency vulnerability scanning
- License compliance (FOSSA)
- Performance testing with Lighthouse

### 4. Database Operations (`.github/workflows/database.yml`)

**Manual Operations:**
- Database backups to S3
- Restore from backup
- Run migrations
- Load seed data

## Environment Configuration

### Required Secrets

```bash
# AWS Configuration
AWS_ACCESS_KEY_ID=<your-aws-access-key>
AWS_SECRET_ACCESS_KEY=<your-aws-secret-key>
AWS_REGION=us-east-1

# Database
DATABASE_URL=postgresql://user:pass@host:port/database
REDIS_URL=redis://host:port/db

# Application Secrets
SECRET_KEY=<your-secret-key>
JWT_SECRET=<your-jwt-secret>

# External Services
OPENAI_API_KEY=<your-openai-key>
STRIPE_SECRET_KEY=<your-stripe-key>

# Monitoring & Notifications
SLACK_WEBHOOK=<your-slack-webhook>
SONAR_TOKEN=<your-sonar-token>
FOSSA_API_KEY=<your-fossa-key>

# Storage
BACKUP_BUCKET=vkarma-backups
```

### Environment Variables

**Staging:**
```bash
ENVIRONMENT=staging
API_URL=https://api-staging.vkarma.ai
FRONTEND_URL=https://staging.vkarma.ai
```

**Production:**
```bash
ENVIRONMENT=production
API_URL=https://api.vkarma.ai
FRONTEND_URL=https://app.vkarma.ai
```

## Docker Images

### API Image (`apps/api/Dockerfile`)

**Features:**
- Multi-stage build for optimized size
- Non-root user for security
- Health checks
- Python 3.11 with FastAPI
- Automatic dependency caching

**Build:**
```bash
docker build -t vkarma-api:latest apps/api/
```

### Web Image (`apps/web/Dockerfile`)

**Features:**
- Next.js 14 optimization
- Static file serving
- Automatic output tracing
- Multi-stage build
- Health checks

**Build:**
```bash
docker build -t vkarma-web:latest apps/web/
```

## Deployment Strategies

### Staging Deployment

1. **Automatic Trigger**: Push to `develop` branch
2. **Process**: Rolling update
3. **Testing**: Smoke tests after deployment
4. **Notification**: Slack alert with deployment status

### Production Deployment

1. **Automatic Trigger**: Push to `main` branch
2. **Process**: Blue-green deployment
3. **Steps**:
   - Deploy to green environment
   - Run health checks
   - Switch traffic to green
   - Scale down blue environment
4. **Rollback**: Automatic on health check failure

### Release Deployment

1. **Manual Trigger**: Create git tag (`v1.0.0`)
2. **Process**: Production deployment with release notes
3. **Artifacts**: Tagged Docker images
4. **Documentation**: Automatic changelog generation

## Testing Strategy

### Test Matrix

| Component | Tests | Coverage |
|-----------|-------|----------|
| Backend | pytest, integration, E2E | >80% |
| Frontend | Jest, React Testing Library, Playwright | >70% |
| Packages | Jest unit tests | >90% |

### Test Commands

```bash
# Backend tests
cd apps/api
pytest --cov=app --cov-report=xml

# Frontend tests
cd apps/web
pnpm test:coverage
pnpm test:e2e

# Package tests
cd packages/slide-ast
pnpm test
```

## Quality Gates

### Code Quality Requirements

1. **Linting**: Zero ESLint/flake8 errors
2. **Formatting**: Code must pass Prettier/Black checks
3. **Type Safety**: TypeScript and mypy validation
4. **Security**: No high/critical vulnerabilities
5. **Coverage**: Minimum coverage thresholds met

### Performance Requirements

1. **Lighthouse Score**: >80 for all categories
2. **API Response Time**: <200ms for most endpoints
3. **Page Load Time**: <2 seconds for initial load
4. **Bundle Size**: Frontend chunks <250KB

## Monitoring & Observability

### Metrics Collection

- **Application**: Prometheus metrics
- **Infrastructure**: CloudWatch/Datadog
- **Performance**: Lighthouse CI
- **Errors**: Sentry integration

### Alerts

- **Deployment Failures**: Slack notifications
- **Performance Degradation**: Automatic alerts
- **Security Issues**: Immediate notifications
- **Database Issues**: Critical alerts

## Security

### Vulnerability Scanning

1. **Container Images**: Trivy scanner
2. **Dependencies**: npm audit / pip-audit
3. **Code Analysis**: SonarCloud security rules
4. **License Compliance**: FOSSA scanning

### Secrets Management

- **GitHub Secrets**: Environment-specific secrets
- **AWS Secrets Manager**: Production credentials
- **Container Registry**: GitHub Container Registry
- **Access Control**: Principle of least privilege

## Troubleshooting

### Common Issues

**Failed Tests:**
```bash
# Check test logs in GitHub Actions
# Run tests locally to reproduce
cd apps/api && pytest -v
cd apps/web && pnpm test
```

**Build Failures:**
```bash
# Check Docker build logs
# Verify Dockerfile syntax
# Check resource limits
```

**Deployment Issues:**
```bash
# Check Kubernetes logs
kubectl logs -f deployment/vkarma-api -n vkarma-production

# Verify service health
kubectl get pods -n vkarma-production
```

### Manual Interventions

**Emergency Rollback:**
```bash
# Rollback to previous deployment
kubectl rollout undo deployment/vkarma-api -n vkarma-production

# Scale up blue environment
kubectl scale deployment vkarma-api-blue --replicas=3 -n vkarma-production
```

**Database Recovery:**
```bash
# Trigger backup restoration
gh workflow run database.yml -f operation=restore -f environment=production -f backup_file=vkarma-20240115-120000.sql
```

## Best Practices

### Development Workflow

1. **Feature Branches**: Work on feature branches
2. **Pull Requests**: All changes via PR
3. **Code Review**: Mandatory peer review
4. **Testing**: Write tests for new features
5. **Documentation**: Update docs with changes

### Deployment Best Practices

1. **Small Changes**: Deploy small, frequent changes
2. **Rollback Plan**: Always have rollback strategy
3. **Health Checks**: Comprehensive health monitoring
4. **Gradual Rollout**: Use blue-green deployment
5. **Communication**: Notify team of deployments

### Security Best Practices

1. **Secrets Rotation**: Regular secret rotation
2. **Access Review**: Quarterly access review
3. **Vulnerability Patching**: Immediate critical patches
4. **Dependency Updates**: Regular dependency updates
5. **Security Training**: Team security awareness

## Maintenance

### Regular Tasks

**Weekly:**
- Review dependency updates
- Check security scan results
- Monitor performance metrics

**Monthly:**
- Update base Docker images
- Review and rotate secrets
- Analyze deployment metrics

**Quarterly:**
- Security audit
- Performance optimization
- Infrastructure cost review
- Disaster recovery testing

### Monitoring Dashboard

Key metrics to monitor:

- **Deployment Success Rate**: >95%
- **Test Pass Rate**: >98%
- **Security Scan Pass Rate**: 100%
- **Performance Score**: >80
- **Deployment Frequency**: Daily
- **Lead Time**: <1 hour
- **Recovery Time**: <15 minutes