# VKarma Seed Data

This directory contains comprehensive seed data for VKarma development and testing.

## Overview

The seed data system provides:

- **Realistic demo data** for development and demos
- **Test data factories** for automated testing
- **Template library** with professional presentation templates
- **Brand kits** with consistent design systems
- **Sample presentations** across different industries

## Data Structure

```
apps/api/
├── data/                    # Static data files
│   ├── templates.json       # Presentation templates
│   ├── brand_kits.json     # Brand kit definitions
│   └── demo_decks.json     # Sample presentation content
├── scripts/
│   ├── seed_data.py        # Main seed data generator
│   ├── factories.py        # Factory classes for test data
│   └── __init__.py
└── manage.py               # CLI for data management
```

## Usage

### Generate All Seed Data

```bash
cd apps/api
python manage.py seed-all
```

This creates:
- 3 demo organizations (Enterprise, Startup, Freelancer)
- 6+ demo users with different roles
- 5+ brand kits with different design themes
- 15+ presentation templates
- 10+ demo projects
- 20+ presentation decks with slides
- Comments, files, and usage data

### Development Workflow

```bash
# Create a complete demo organization
python manage.py create-demo-org --name "My Demo Org" --num-users 5

# Load just templates and brand kits
python manage.py load-templates

# Generate usage analytics data
python manage.py generate-usage-data --days 90

# Check database status
python manage.py status

# Reset everything (careful!)
python manage.py reset-data
```

### Using Factories in Tests

```python
from scripts.factories import (
    OrganizationFactory,
    UserFactory,
    DeckFactory,
    create_complete_project
)

# Create individual objects
org = OrganizationFactory()
user = UserFactory(organization=org)
deck = DeckFactory(creator=user)

# Create complete project with related data
project_data = create_complete_project(
    num_decks=3,
    num_slides_per_deck=8
)
```

## Data Categories

### Organizations

Three types of demo organizations:

1. **TechCorp Inc** (Enterprise)
   - Plan: Enterprise
   - Theme: Corporate
   - Users: 3 (Owner, Admin, Member)

2. **StartupXYZ** (Growing Startup)
   - Plan: Pro
   - Theme: Modern
   - Users: 2 (Owner, Member)

3. **Freelancer Studio** (Individual)
   - Plan: Free
   - Theme: Creative
   - Users: 1 (Owner)

### Templates

Professional templates covering:

- **Corporate Executive Summary**: Clean, professional layouts
- **Financial Report**: Chart-focused layouts for financial data
- **Startup Pitch Deck**: Modern, vibrant designs for pitches
- **Creative Portfolio**: Artistic layouts for creative work
- **Educational Presentation**: Clear, accessible educational content

### Brand Kits

Design systems with:

- **Color palettes**: Primary, secondary, accent, neutral colors
- **Typography**: Heading and body font combinations
- **Spacing**: Consistent spacing scales
- **Effects**: Shadows, borders, gradients

### Demo Content

Sample presentations include:

- **AI in Healthcare**: Technology industry presentation
- **Sustainable Energy Solutions**: Financial/investment presentation
- **Digital Marketing Trends**: Marketing strategy presentation
- **Remote Work Best Practices**: Educational/training content

## Customization

### Adding New Templates

1. Edit `data/templates.json`
2. Add template definition with slides and styling
3. Run `python manage.py load-templates`

### Custom Brand Kits

1. Edit `data/brand_kits.json`
2. Define colors, fonts, and design tokens
3. Reload with management command

### Factory Customization

Extend factories for specific test scenarios:

```python
class CustomUserFactory(UserFactory):
    role = "admin"
    is_active = True
    
    @factory.post_generation
    def create_projects(obj, create, extracted, **kwargs):
        if create:
            # Create 3 projects for this user
            for i in range(3):
                ProjectFactory(owner=obj)
```

## Data Relationships

```mermaid
graph TB
    Org[Organization] --> User[Users]
    Org --> BrandKit[Brand Kits]
    BrandKit --> Template[Templates]
    User --> Project[Projects]
    Project --> Deck[Decks]
    Deck --> Slide[Slides]
    Deck --> Comment[Comments]
    Deck --> DynamicBinding[Dynamic Bindings]
    User --> File[Files]
    Org --> UsageRecord[Usage Records]
```

## Environment Setup

### Database

Seed data works with any environment:

```bash
# Development
DATABASE_URL=postgresql://user:pass@localhost/vkarma_dev

# Testing
DATABASE_URL=postgresql://user:pass@localhost/vkarma_test

# Docker
DATABASE_URL=postgresql://user:pass@postgres:5432/vkarma
```

### File Storage

Sample files reference placeholder URLs. For development:

```bash
# Use local MinIO
MINIO_ENDPOINT=localhost:9000
MINIO_BUCKET_NAME=vkarma-dev

# Or mock file operations
MOCK_FILE_STORAGE=true
```

## Performance

### Generation Time

- Full seed data: ~30 seconds
- Organizations + Users: ~5 seconds
- Templates only: ~2 seconds

### Database Size

Estimated storage after full seed:
- ~500 records across all tables
- ~2MB of JSON data
- Minimal file storage (placeholder URLs)

## Best Practices

### Development

1. **Use factories** for test data generation
2. **Reset data** between test runs
3. **Load minimal data** for fast iteration
4. **Use realistic content** for better UX testing

### Testing

1. **Isolate tests** with fresh data
2. **Mock external services** (AI, billing)
3. **Use deterministic factories** for predictable tests
4. **Clean up** after tests complete

### Production

⚠️ **Never run seed data in production!**

- Seed scripts include safety checks
- Use separate data migration scripts
- Backup before any data operations

## Troubleshooting

### Common Issues

**Database connection errors:**
```bash
# Check connection
python -c "from app.core.database import engine; print('OK')"

# Verify tables exist
python manage.py status
```

**Factory import errors:**
```bash
# Check imports
python -c "from scripts.factories import UserFactory; print('OK')"
```

**Slow generation:**
```bash
# Generate smaller dataset
python manage.py create-demo-org --num-users 2 --num-projects 1
```

### Reset and Recovery

```bash
# Reset all data
python manage.py reset-data

# Regenerate minimal dataset
python manage.py load-templates
python manage.py create-demo-org --name "Test Org" --num-users 1
```

## Contributing

### Adding New Data

1. Update JSON files in `data/`
2. Extend factories in `scripts/factories.py`
3. Add management commands if needed
4. Update this documentation

### Testing Seed Data

```bash
# Run seed data tests
pytest tests/test_seed_data.py

# Test factories
pytest tests/test_factories.py
```