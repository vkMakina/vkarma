"""
Seed data generation for VKarma development and testing
"""
import asyncio
import os
import uuid
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.models import (
    User, Organization, Project, Deck, Slide, Template, BrandKit,
    DynamicBinding, Comment, File, UsageRecord, Subscription
)
from app.core.auth import get_password_hash

settings = get_settings()


class SeedDataGenerator:
    """Generate seed data for development and testing"""
    
    def __init__(self, engine):
        self.engine = engine
        self.async_session = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )
    
    async def generate_all(self):
        """Generate all seed data"""
        print("🌱 Starting seed data generation...")
        
        async with self.async_session() as session:
            # Create demo organizations
            orgs = await self._create_organizations(session)
            
            # Create demo users
            users = await self._create_users(session, orgs)
            
            # Create brand kits
            brand_kits = await self._create_brand_kits(session, orgs)
            
            # Create templates
            templates = await self._create_templates(session, brand_kits)
            
            # Create projects
            projects = await self._create_projects(session, orgs, users)
            
            # Create demo decks
            decks = await self._create_decks(session, projects, users, templates)
            
            # Create slides for decks
            await self._create_slides(session, decks, templates)
            
            # Create dynamic bindings
            await self._create_dynamic_bindings(session, decks)
            
            # Create comments
            await self._create_comments(session, decks, users)
            
            # Create files
            await self._create_files(session, orgs, users)
            
            # Create usage records
            await self._create_usage_records(session, orgs)
            
            await session.commit()
            
        print("✅ Seed data generation completed!")
    
    async def _create_organizations(self, session: AsyncSession):
        """Create demo organizations"""
        print("Creating organizations...")
        
        organizations = [
            Organization(
                id=str(uuid.uuid4()),
                name="TechCorp Inc",
                plan="enterprise",
                settings={
                    "theme": "corporate",
                    "branding": {
                        "logo_url": "https://example.com/logos/techcorp.png",
                        "primary_color": "#1f2937",
                        "secondary_color": "#3b82f6"
                    }
                },
                created_at=datetime.utcnow() - timedelta(days=90),
                updated_at=datetime.utcnow()
            ),
            Organization(
                id=str(uuid.uuid4()),
                name="StartupXYZ",
                plan="pro",
                settings={
                    "theme": "modern",
                    "branding": {
                        "primary_color": "#10b981",
                        "secondary_color": "#f59e0b"
                    }
                },
                created_at=datetime.utcnow() - timedelta(days=45),
                updated_at=datetime.utcnow()
            ),
            Organization(
                id=str(uuid.uuid4()),
                name="Freelancer Studio",
                plan="free",
                settings={
                    "theme": "creative",
                    "branding": {
                        "primary_color": "#8b5cf6",
                        "secondary_color": "#ec4899"
                    }
                },
                created_at=datetime.utcnow() - timedelta(days=15),
                updated_at=datetime.utcnow()
            )
        ]
        
        for org in organizations:
            session.add(org)
        
        await session.flush()
        return organizations
    
    async def _create_users(self, session: AsyncSession, organizations):
        """Create demo users"""
        print("Creating users...")
        
        users = []
        user_data = [
            # TechCorp users
            {
                "email": "john.doe@techcorp.com",
                "name": "John Doe",
                "role": "owner",
                "org_index": 0
            },
            {
                "email": "jane.smith@techcorp.com",
                "name": "Jane Smith",
                "role": "admin",
                "org_index": 0
            },
            {
                "email": "mike.wilson@techcorp.com",
                "name": "Mike Wilson",
                "role": "member",
                "org_index": 0
            },
            # StartupXYZ users
            {
                "email": "sarah.chen@startupxyz.com",
                "name": "Sarah Chen",
                "role": "owner",
                "org_index": 1
            },
            {
                "email": "alex.rodriguez@startupxyz.com",
                "name": "Alex Rodriguez",
                "role": "member",
                "org_index": 1
            },
            # Freelancer Studio user
            {
                "email": "emma.creative@freelancer.studio",
                "name": "Emma Creative",
                "role": "owner",
                "org_index": 2
            }
        ]
        
        for user_info in user_data:
            user = User(
                id=str(uuid.uuid4()),
                email=user_info["email"],
                hashed_password=get_password_hash("demo123"),
                name=user_info["name"],
                role=user_info["role"],
                organization_id=organizations[user_info["org_index"]].id,
                is_active=True,
                created_at=datetime.utcnow() - timedelta(days=30),
                updated_at=datetime.utcnow()
            )
            users.append(user)
            session.add(user)
        
        await session.flush()
        return users
    
    async def _create_brand_kits(self, session: AsyncSession, organizations):
        """Create brand kits"""
        print("Creating brand kits...")
        
        brand_kits = []
        
        # TechCorp Brand Kit
        techcorp_kit = BrandKit(
            id=str(uuid.uuid4()),
            name="TechCorp Corporate Identity",
            organization_id=organizations[0].id,
            colors={
                "primary": "#1f2937",
                "secondary": "#3b82f6",
                "accent": "#10b981",
                "neutral": "#6b7280",
                "background": "#f9fafb"
            },
            fonts={
                "heading": {
                    "family": "Inter",
                    "weights": ["400", "600", "700"],
                    "fallback": "sans-serif"
                },
                "body": {
                    "family": "Inter",
                    "weights": ["400", "500"],
                    "fallback": "sans-serif"
                }
            },
            logo_settings={
                "primary_logo": "https://example.com/logos/techcorp-primary.svg",
                "white_logo": "https://example.com/logos/techcorp-white.svg",
                "icon": "https://example.com/logos/techcorp-icon.svg"
            },
            created_at=datetime.utcnow() - timedelta(days=80),
            updated_at=datetime.utcnow()
        )
        brand_kits.append(techcorp_kit)
        session.add(techcorp_kit)
        
        # StartupXYZ Brand Kit
        startup_kit = BrandKit(
            id=str(uuid.uuid4()),
            name="StartupXYZ Vibrant Brand",
            organization_id=organizations[1].id,
            colors={
                "primary": "#10b981",
                "secondary": "#f59e0b",
                "accent": "#3b82f6",
                "neutral": "#374151",
                "background": "#ffffff"
            },
            fonts={
                "heading": {
                    "family": "Poppins",
                    "weights": ["500", "600", "700"],
                    "fallback": "sans-serif"
                },
                "body": {
                    "family": "Source Sans Pro",
                    "weights": ["400", "600"],
                    "fallback": "sans-serif"
                }
            },
            logo_settings={
                "primary_logo": "https://example.com/logos/startup-primary.svg",
                "white_logo": "https://example.com/logos/startup-white.svg"
            },
            created_at=datetime.utcnow() - timedelta(days=40),
            updated_at=datetime.utcnow()
        )
        brand_kits.append(startup_kit)
        session.add(startup_kit)
        
        # Freelancer Creative Kit
        creative_kit = BrandKit(
            id=str(uuid.uuid4()),
            name="Creative Studio Brand",
            organization_id=organizations[2].id,
            colors={
                "primary": "#8b5cf6",
                "secondary": "#ec4899",
                "accent": "#06b6d4",
                "neutral": "#64748b",
                "background": "#fafafa"
            },
            fonts={
                "heading": {
                    "family": "Playfair Display",
                    "weights": ["400", "700"],
                    "fallback": "serif"
                },
                "body": {
                    "family": "Open Sans",
                    "weights": ["400", "600"],
                    "fallback": "sans-serif"
                }
            },
            logo_settings={
                "primary_logo": "https://example.com/logos/creative-primary.svg"
            },
            created_at=datetime.utcnow() - timedelta(days=10),
            updated_at=datetime.utcnow()
        )
        brand_kits.append(creative_kit)
        session.add(creative_kit)
        
        await session.flush()
        return brand_kits
    
    async def _create_templates(self, session: AsyncSession, brand_kits):
        """Create presentation templates"""
        print("Creating templates...")
        
        templates = []
        
        # Corporate templates
        corporate_templates = [
            {
                "name": "Corporate Executive Summary",
                "description": "Professional template for executive presentations",
                "category": "business",
                "brand_kit_id": brand_kits[0].id,
                "layout_config": {
                    "slides": [
                        {
                            "type": "title_slide",
                            "layout": "centered",
                            "elements": ["title", "subtitle", "logo"]
                        },
                        {
                            "type": "content_slide",
                            "layout": "title_content",
                            "elements": ["title", "content", "footer"]
                        },
                        {
                            "type": "two_column",
                            "layout": "split",
                            "elements": ["title", "left_content", "right_content"]
                        }
                    ]
                }
            },
            {
                "name": "Financial Report Template",
                "description": "Template for financial presentations with charts",
                "category": "finance",
                "brand_kit_id": brand_kits[0].id,
                "layout_config": {
                    "slides": [
                        {
                            "type": "title_slide",
                            "layout": "centered"
                        },
                        {
                            "type": "chart_slide",
                            "layout": "chart_focused",
                            "elements": ["title", "chart", "insights"]
                        }
                    ]
                }
            }
        ]
        
        # Startup templates
        startup_templates = [
            {
                "name": "Pitch Deck Template",
                "description": "Modern template for startup pitch presentations",
                "category": "startup",
                "brand_kit_id": brand_kits[1].id,
                "layout_config": {
                    "slides": [
                        {
                            "type": "title_slide",
                            "layout": "hero"
                        },
                        {
                            "type": "problem_slide",
                            "layout": "icon_content"
                        },
                        {
                            "type": "solution_slide",
                            "layout": "feature_highlight"
                        }
                    ]
                }
            },
            {
                "name": "Product Demo Template",
                "description": "Template for product demonstrations",
                "category": "product",
                "brand_kit_id": brand_kits[1].id,
                "layout_config": {
                    "slides": [
                        {
                            "type": "demo_slide",
                            "layout": "screenshot_focus"
                        }
                    ]
                }
            }
        ]
        
        # Creative templates
        creative_templates = [
            {
                "name": "Creative Portfolio",
                "description": "Artistic template for showcasing creative work",
                "category": "creative",
                "brand_kit_id": brand_kits[2].id,
                "layout_config": {
                    "slides": [
                        {
                            "type": "portfolio_slide",
                            "layout": "gallery"
                        }
                    ]
                }
            }
        ]
        
        all_template_data = corporate_templates + startup_templates + creative_templates
        
        for template_data in all_template_data:
            template = Template(
                id=str(uuid.uuid4()),
                name=template_data["name"],
                description=template_data["description"],
                category=template_data["category"],
                brand_kit_id=template_data["brand_kit_id"],
                layout_config=template_data["layout_config"],
                is_public=True,
                created_at=datetime.utcnow() - timedelta(days=60),
                updated_at=datetime.utcnow()
            )
            templates.append(template)
            session.add(template)
        
        await session.flush()
        return templates
    
    async def _create_projects(self, session: AsyncSession, organizations, users):
        """Create demo projects"""
        print("Creating projects...")
        
        projects = []
        
        project_data = [
            # TechCorp projects
            {
                "name": "Q4 Board Presentation",
                "description": "Quarterly board meeting presentation materials",
                "org_index": 0,
                "owner_index": 0
            },
            {
                "name": "Product Launch Campaign",
                "description": "Materials for new product launch",
                "org_index": 0,
                "owner_index": 1
            },
            # StartupXYZ projects
            {
                "name": "Series A Pitch Deck",
                "description": "Investor pitch presentation for Series A funding",
                "org_index": 1,
                "owner_index": 3
            },
            {
                "name": "Customer Success Stories",
                "description": "Case studies and testimonials presentation",
                "org_index": 1,
                "owner_index": 4
            },
            # Freelancer projects
            {
                "name": "Client Portfolio 2024",
                "description": "Showcase of creative work for potential clients",
                "org_index": 2,
                "owner_index": 5
            }
        ]
        
        for i, proj_data in enumerate(project_data):
            project = Project(
                id=str(uuid.uuid4()),
                name=proj_data["name"],
                description=proj_data["description"],
                organization_id=organizations[proj_data["org_index"]].id,
                owner_id=users[proj_data["owner_index"]].id,
                created_at=datetime.utcnow() - timedelta(days=30 - i*5),
                updated_at=datetime.utcnow()
            )
            projects.append(project)
            session.add(project)
        
        await session.flush()
        return projects
    
    async def _create_decks(self, session: AsyncSession, projects, users, templates):
        """Create demo presentation decks"""
        print("Creating presentation decks...")
        
        decks = []
        
        deck_data = [
            # TechCorp decks
            {
                "title": "Q4 2023 Financial Results",
                "description": "Comprehensive financial performance review",
                "project_index": 0,
                "creator_index": 0,
                "template_index": 1,  # Financial template
                "status": "published"
            },
            {
                "title": "Strategic Roadmap 2024",
                "description": "Company strategic direction and initiatives",
                "project_index": 0,
                "creator_index": 0,
                "template_index": 0,  # Executive template
                "status": "draft"
            },
            {
                "title": "Product X Launch Plan",
                "description": "Go-to-market strategy for new product",
                "project_index": 1,
                "creator_index": 1,
                "template_index": 0,
                "status": "in_review"
            },
            # StartupXYZ decks
            {
                "title": "StartupXYZ Pitch Deck",
                "description": "Series A investor presentation",
                "project_index": 2,
                "creator_index": 3,
                "template_index": 2,  # Pitch deck template
                "status": "published"
            },
            {
                "title": "Product Demo Presentation",
                "description": "Live product demonstration for prospects",
                "project_index": 3,
                "creator_index": 4,
                "template_index": 3,  # Product demo template
                "status": "published"
            },
            # Freelancer deck
            {
                "title": "Creative Portfolio 2024",
                "description": "Showcase of creative projects and capabilities",
                "project_index": 4,
                "creator_index": 5,
                "template_index": 4,  # Creative template
                "status": "published"
            }
        ]
        
        for deck_info in deck_data:
            deck = Deck(
                id=str(uuid.uuid4()),
                title=deck_info["title"],
                description=deck_info["description"],
                project_id=projects[deck_info["project_index"]].id,
                creator_id=users[deck_info["creator_index"]].id,
                template_id=templates[deck_info["template_index"]].id,
                status=deck_info["status"],
                settings={
                    "auto_save": True,
                    "collaboration_enabled": True,
                    "export_formats": ["pptx", "pdf"]
                },
                created_at=datetime.utcnow() - timedelta(days=20),
                updated_at=datetime.utcnow() - timedelta(days=2)
            )
            decks.append(deck)
            session.add(deck)
        
        await session.flush()
        return decks
    
    async def _create_slides(self, session: AsyncSession, decks, templates):
        """Create slides for demo decks"""
        print("Creating slides...")
        
        # Sample slide content for different types
        slide_contents = {
            "title": [
                {
                    "title": "Q4 2023 Financial Results",
                    "subtitle": "Strong Performance Across All Metrics",
                    "content": {"logo": True, "date": "December 2023"}
                },
                {
                    "title": "Strategic Roadmap 2024",
                    "subtitle": "Driving Innovation and Growth",
                    "content": {"logo": True, "date": "January 2024"}
                }
            ],
            "content": [
                {
                    "title": "Executive Summary",
                    "content": {
                        "bullet_points": [
                            "Revenue increased 23% year-over-year to $2.4B",
                            "Operating margin improved to 18.5%",
                            "Customer base grew 31% to 450,000 active users",
                            "Successfully launched 3 major product features"
                        ]
                    }
                },
                {
                    "title": "Market Opportunity",
                    "content": {
                        "text": "The global market for our solutions is expected to reach $50B by 2026, representing a significant opportunity for continued growth.",
                        "bullet_points": [
                            "TAM: $50B by 2026",
                            "Current market penetration: 2.1%",
                            "Key growth drivers: Digital transformation, AI adoption"
                        ]
                    }
                }
            ],
            "chart": [
                {
                    "title": "Revenue Growth Trend",
                    "content": {
                        "chart_type": "line",
                        "data": {
                            "labels": ["Q1", "Q2", "Q3", "Q4"],
                            "datasets": [{
                                "label": "Revenue ($M)",
                                "data": [520, 580, 630, 670]
                            }]
                        }
                    }
                }
            ]
        }
        
        for deck in decks:
            # Create 5-8 slides per deck
            num_slides = 6
            
            for i in range(num_slides):
                slide_type = ["title", "content", "content", "chart", "content", "content"][i]
                content_options = slide_contents.get(slide_type, slide_contents["content"])
                content = content_options[i % len(content_options)]
                
                slide = Slide(
                    id=str(uuid.uuid4()),
                    deck_id=deck.id,
                    order_index=i,
                    slide_type=slide_type,
                    title=content.get("title", f"Slide {i+1}"),
                    content=content.get("content", {}),
                    layout_config={
                        "template": slide_type,
                        "theme": "default",
                        "animations": True if i > 0 else False
                    },
                    created_at=datetime.utcnow() - timedelta(days=15),
                    updated_at=datetime.utcnow() - timedelta(days=1)
                )
                session.add(slide)
        
        await session.flush()
    
    async def _create_dynamic_bindings(self, session: AsyncSession, decks):
        """Create dynamic data bindings"""
        print("Creating dynamic bindings...")
        
        # Create some dynamic bindings for live data
        binding_configs = [
            {
                "name": "Real-time Revenue",
                "data_source": "internal_api",
                "endpoint": "/api/metrics/revenue",
                "refresh_interval": 300,  # 5 minutes
                "chart_type": "line"
            },
            {
                "name": "Customer Count",
                "data_source": "database",
                "query": "SELECT COUNT(*) FROM customers WHERE active = true",
                "refresh_interval": 3600,  # 1 hour
                "chart_type": "number"
            },
            {
                "name": "Market Data",
                "data_source": "external_api",
                "endpoint": "https://api.marketdata.com/stocks/TECH",
                "refresh_interval": 60,  # 1 minute
                "chart_type": "candlestick"
            }
        ]
        
        for deck in decks[:3]:  # Add bindings to first 3 decks
            for binding_config in binding_configs:
                binding = DynamicBinding(
                    id=str(uuid.uuid4()),
                    deck_id=deck.id,
                    name=binding_config["name"],
                    data_source=binding_config["data_source"],
                    config={
                        "endpoint": binding_config.get("endpoint"),
                        "query": binding_config.get("query"),
                        "refresh_interval": binding_config["refresh_interval"],
                        "chart_type": binding_config["chart_type"]
                    },
                    is_active=True,
                    created_at=datetime.utcnow() - timedelta(days=10),
                    updated_at=datetime.utcnow()
                )
                session.add(binding)
        
        await session.flush()
    
    async def _create_comments(self, session: AsyncSession, decks, users):
        """Create comments on decks"""
        print("Creating comments...")
        
        comment_texts = [
            "Great work on the executive summary!",
            "Can we add more detail on the market analysis?",
            "The charts look fantastic - very clear visualization",
            "Should we include competitor comparison?",
            "Love the new brand colors throughout",
            "Consider adding a timeline for the roadmap",
            "The financial projections need review",
            "Excellent storytelling in this presentation"
        ]
        
        for deck in decks:
            # Add 2-4 comments per deck
            num_comments = (hash(deck.id) % 3) + 2
            
            for i in range(num_comments):
                comment = Comment(
                    id=str(uuid.uuid4()),
                    deck_id=deck.id,
                    user_id=users[(hash(deck.id) + i) % len(users)].id,
                    content=comment_texts[i % len(comment_texts)],
                    position={"slide": i, "x": 100 + i*50, "y": 200 + i*30},
                    created_at=datetime.utcnow() - timedelta(days=5-i),
                    updated_at=datetime.utcnow() - timedelta(days=5-i)
                )
                session.add(comment)
        
        await session.flush()
    
    async def _create_files(self, session: AsyncSession, organizations, users):
        """Create file records"""
        print("Creating files...")
        
        file_data = [
            {
                "filename": "company-logo.svg",
                "original_filename": "TechCorp_Logo_2023.svg",
                "file_type": "image/svg+xml",
                "file_size": 24576,
                "org_index": 0,
                "user_index": 0
            },
            {
                "filename": "financial-data.xlsx",
                "original_filename": "Q4_Financial_Data.xlsx",
                "file_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "file_size": 1048576,
                "org_index": 0,
                "user_index": 1
            },
            {
                "filename": "product-screenshots.zip",
                "original_filename": "Product_Screenshots_v2.zip",
                "file_type": "application/zip",
                "file_size": 5242880,
                "org_index": 1,
                "user_index": 3
            }
        ]
        
        for file_info in file_data:
            file_record = File(
                id=str(uuid.uuid4()),
                filename=file_info["filename"],
                original_filename=file_info["original_filename"],
                file_type=file_info["file_type"],
                file_size=file_info["file_size"],
                storage_path=f"uploads/{organizations[file_info['org_index']].id}/{file_info['filename']}",
                organization_id=organizations[file_info["org_index"]].id,
                uploaded_by=users[file_info["user_index"]].id,
                created_at=datetime.utcnow() - timedelta(days=20),
                updated_at=datetime.utcnow() - timedelta(days=20)
            )
            session.add(file_record)
        
        await session.flush()
    
    async def _create_usage_records(self, session: AsyncSession, organizations):
        """Create usage tracking records"""
        print("Creating usage records...")
        
        usage_types = [
            "slides_created",
            "exports_generated", 
            "storage_used",
            "ai_requests",
            "collaborators_added"
        ]
        
        for org in organizations:
            # Create usage records for the past 30 days
            for days_ago in range(30):
                date = datetime.utcnow() - timedelta(days=days_ago)
                
                for usage_type in usage_types:
                    # Generate realistic usage patterns
                    base_amount = {
                        "slides_created": 3,
                        "exports_generated": 1,
                        "storage_used": 10485760,  # 10MB
                        "ai_requests": 5,
                        "collaborators_added": 0.1
                    }[usage_type]
                    
                    # Add some randomness
                    multiplier = 0.5 + (hash(f"{org.id}{date.date()}{usage_type}") % 1000) / 1000
                    amount = int(base_amount * multiplier)
                    
                    if amount > 0:
                        usage_record = UsageRecord(
                            id=str(uuid.uuid4()),
                            organization_id=org.id,
                            usage_type=usage_type,
                            amount=amount,
                            metadata={"generated": True},
                            created_at=date
                        )
                        session.add(usage_record)
        
        await session.flush()


async def run_seed_data():
    """Run seed data generation"""
    print("🚀 VKarma Seed Data Generator")
    print("============================")
    
    # Create database engine
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=False,
    )
    
    try:
        generator = SeedDataGenerator(engine)
        await generator.generate_all()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run_seed_data())