"""
Factory classes for generating test data using Factory Boy
"""
import factory
import uuid
from datetime import datetime, timedelta
from factory.alchemy import SQLAlchemyModelFactory
from faker import Faker

from app.models import (
    User, Organization, Project, Deck, Slide, Template, BrandKit,
    DynamicBinding, Comment, File, UsageRecord
)
from app.core.auth import get_password_hash

fake = Faker()


class OrganizationFactory(SQLAlchemyModelFactory):
    """Factory for creating Organization instances"""
    
    class Meta:
        model = Organization
        sqlalchemy_session_persistence = "commit"
    
    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    name = factory.Faker('company')
    plan = factory.Iterator(['free', 'pro', 'enterprise'])
    settings = factory.LazyFunction(lambda: {
        'theme': fake.random_element(['corporate', 'modern', 'creative']),
        'branding': {
            'primary_color': fake.hex_color(),
            'secondary_color': fake.hex_color()
        }
    })
    created_at = factory.LazyFunction(lambda: datetime.utcnow() - timedelta(days=fake.random_int(1, 90)))
    updated_at = factory.LazyFunction(datetime.utcnow)


class UserFactory(SQLAlchemyModelFactory):
    """Factory for creating User instances"""
    
    class Meta:
        model = User
        sqlalchemy_session_persistence = "commit"
    
    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    email = factory.Faker('email')
    name = factory.Faker('name')
    hashed_password = factory.LazyFunction(lambda: get_password_hash('testpass123'))
    role = factory.Iterator(['owner', 'admin', 'member'])
    is_active = True
    organization = factory.SubFactory(OrganizationFactory)
    created_at = factory.LazyFunction(lambda: datetime.utcnow() - timedelta(days=fake.random_int(1, 60)))
    updated_at = factory.LazyFunction(datetime.utcnow)


class BrandKitFactory(SQLAlchemyModelFactory):
    """Factory for creating BrandKit instances"""
    
    class Meta:
        model = BrandKit
        sqlalchemy_session_persistence = "commit"
    
    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    name = factory.Faker('catch_phrase')
    organization = factory.SubFactory(OrganizationFactory)
    colors = factory.LazyFunction(lambda: {
        'primary': fake.hex_color(),
        'secondary': fake.hex_color(),
        'accent': fake.hex_color(),
        'neutral': fake.hex_color(),
        'background': fake.hex_color()
    })
    fonts = factory.LazyFunction(lambda: {
        'heading': {
            'family': fake.random_element(['Inter', 'Roboto', 'Open Sans', 'Poppins']),
            'weights': ['400', '600', '700'],
            'fallback': 'sans-serif'
        },
        'body': {
            'family': fake.random_element(['Inter', 'Roboto', 'Source Sans Pro']),
            'weights': ['400', '500'],
            'fallback': 'sans-serif'
        }
    })
    logo_settings = factory.LazyFunction(lambda: {
        'primary_logo': fake.image_url(),
        'white_logo': fake.image_url(),
        'icon': fake.image_url()
    })
    created_at = factory.LazyFunction(lambda: datetime.utcnow() - timedelta(days=fake.random_int(1, 60)))
    updated_at = factory.LazyFunction(datetime.utcnow)


class TemplateFactory(SQLAlchemyModelFactory):
    """Factory for creating Template instances"""
    
    class Meta:
        model = Template
        sqlalchemy_session_persistence = "commit"
    
    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    name = factory.Faker('catch_phrase')
    description = factory.Faker('text', max_nb_chars=200)
    category = factory.Iterator(['business', 'creative', 'education', 'startup', 'finance'])
    brand_kit = factory.SubFactory(BrandKitFactory)
    layout_config = factory.LazyFunction(lambda: {
        'slides': [
            {
                'type': 'title_slide',
                'layout': 'centered',
                'elements': ['title', 'subtitle', 'logo']
            },
            {
                'type': 'content_slide',
                'layout': 'title_content',
                'elements': ['title', 'content', 'footer']
            }
        ]
    })
    is_public = True
    created_at = factory.LazyFunction(lambda: datetime.utcnow() - timedelta(days=fake.random_int(1, 90)))
    updated_at = factory.LazyFunction(datetime.utcnow)


class ProjectFactory(SQLAlchemyModelFactory):
    """Factory for creating Project instances"""
    
    class Meta:
        model = Project
        sqlalchemy_session_persistence = "commit"
    
    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    name = factory.Faker('catch_phrase')
    description = factory.Faker('text', max_nb_chars=300)
    organization = factory.SubFactory(OrganizationFactory)
    owner = factory.SubFactory(UserFactory)
    created_at = factory.LazyFunction(lambda: datetime.utcnow() - timedelta(days=fake.random_int(1, 30)))
    updated_at = factory.LazyFunction(datetime.utcnow)


class DeckFactory(SQLAlchemyModelFactory):
    """Factory for creating Deck instances"""
    
    class Meta:
        model = Deck
        sqlalchemy_session_persistence = "commit"
    
    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    title = factory.Faker('catch_phrase')
    description = factory.Faker('text', max_nb_chars=250)
    project = factory.SubFactory(ProjectFactory)
    creator = factory.SubFactory(UserFactory)
    template = factory.SubFactory(TemplateFactory)
    status = factory.Iterator(['draft', 'in_review', 'published'])
    settings = factory.LazyFunction(lambda: {
        'auto_save': True,
        'collaboration_enabled': True,
        'export_formats': ['pptx', 'pdf']
    })
    created_at = factory.LazyFunction(lambda: datetime.utcnow() - timedelta(days=fake.random_int(1, 20)))
    updated_at = factory.LazyFunction(datetime.utcnow)


class SlideFactory(SQLAlchemyModelFactory):
    """Factory for creating Slide instances"""
    
    class Meta:
        model = Slide
        sqlalchemy_session_persistence = "commit"
    
    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    deck = factory.SubFactory(DeckFactory)
    order_index = factory.Sequence(lambda n: n)
    slide_type = factory.Iterator(['title', 'content', 'chart', 'image', 'two_column'])
    title = factory.Faker('sentence', nb_words=4)
    content = factory.LazyFunction(lambda: {
        'text': fake.text(max_nb_chars=500),
        'bullet_points': [fake.sentence() for _ in range(3)],
        'image_url': fake.image_url() if fake.boolean() else None
    })
    layout_config = factory.LazyFunction(lambda: {
        'template': fake.random_element(['default', 'centered', 'split']),
        'theme': 'default',
        'animations': fake.boolean()
    })
    created_at = factory.LazyFunction(lambda: datetime.utcnow() - timedelta(days=fake.random_int(1, 15)))
    updated_at = factory.LazyFunction(datetime.utcnow)


class DynamicBindingFactory(SQLAlchemyModelFactory):
    """Factory for creating DynamicBinding instances"""
    
    class Meta:
        model = DynamicBinding
        sqlalchemy_session_persistence = "commit"
    
    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    deck = factory.SubFactory(DeckFactory)
    name = factory.Faker('word')
    data_source = factory.Iterator(['internal_api', 'database', 'external_api'])
    config = factory.LazyFunction(lambda: {
        'endpoint': fake.url(),
        'refresh_interval': fake.random_int(60, 3600),
        'chart_type': fake.random_element(['line', 'bar', 'pie', 'number'])
    })
    is_active = True
    created_at = factory.LazyFunction(lambda: datetime.utcnow() - timedelta(days=fake.random_int(1, 10)))
    updated_at = factory.LazyFunction(datetime.utcnow)


class CommentFactory(SQLAlchemyModelFactory):
    """Factory for creating Comment instances"""
    
    class Meta:
        model = Comment
        sqlalchemy_session_persistence = "commit"
    
    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    deck = factory.SubFactory(DeckFactory)
    user = factory.SubFactory(UserFactory)
    content = factory.Faker('text', max_nb_chars=200)
    position = factory.LazyFunction(lambda: {
        'slide': fake.random_int(0, 10),
        'x': fake.random_int(0, 1000),
        'y': fake.random_int(0, 700)
    })
    created_at = factory.LazyFunction(lambda: datetime.utcnow() - timedelta(days=fake.random_int(1, 7)))
    updated_at = factory.LazyFunction(datetime.utcnow)


class FileFactory(SQLAlchemyModelFactory):
    """Factory for creating File instances"""
    
    class Meta:
        model = File
        sqlalchemy_session_persistence = "commit"
    
    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    filename = factory.LazyFunction(lambda: f"{fake.uuid4()}.{fake.file_extension()}")
    original_filename = factory.Faker('file_name')
    file_type = factory.Iterator([
        'image/jpeg', 'image/png', 'image/svg+xml',
        'application/pdf', 'text/plain',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    ])
    file_size = factory.LazyFunction(lambda: fake.random_int(1024, 10485760))
    storage_path = factory.LazyAttribute(lambda obj: f"uploads/{fake.uuid4()}/{obj.filename}")
    organization = factory.SubFactory(OrganizationFactory)
    uploaded_by = factory.SubFactory(UserFactory)
    created_at = factory.LazyFunction(lambda: datetime.utcnow() - timedelta(days=fake.random_int(1, 30)))
    updated_at = factory.LazyFunction(datetime.utcnow)


class UsageRecordFactory(SQLAlchemyModelFactory):
    """Factory for creating UsageRecord instances"""
    
    class Meta:
        model = UsageRecord
        sqlalchemy_session_persistence = "commit"
    
    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    organization = factory.SubFactory(OrganizationFactory)
    usage_type = factory.Iterator([
        'slides_created', 'exports_generated', 'storage_used',
        'ai_requests', 'collaborators_added'
    ])
    amount = factory.LazyFunction(lambda: fake.random_int(1, 100))
    metadata = factory.LazyFunction(lambda: {'generated': True})
    created_at = factory.LazyFunction(lambda: datetime.utcnow() - timedelta(days=fake.random_int(1, 30)))


# Convenience functions for creating related objects

def create_organization_with_users(num_users=3):
    """Create an organization with multiple users"""
    org = OrganizationFactory()
    users = []
    
    # Create owner
    owner = UserFactory(organization=org, role='owner')
    users.append(owner)
    
    # Create additional users
    for i in range(num_users - 1):
        role = 'admin' if i == 0 else 'member'
        user = UserFactory(organization=org, role=role)
        users.append(user)
    
    return org, users


def create_complete_project(num_decks=2, num_slides_per_deck=5):
    """Create a complete project with decks and slides"""
    org, users = create_organization_with_users()
    brand_kit = BrandKitFactory(organization=org)
    template = TemplateFactory(brand_kit=brand_kit)
    project = ProjectFactory(organization=org, owner=users[0])
    
    decks = []
    for _ in range(num_decks):
        deck = DeckFactory(project=project, creator=users[0], template=template)
        
        # Create slides for the deck
        for i in range(num_slides_per_deck):
            SlideFactory(deck=deck, order_index=i)
        
        # Add some comments
        for user in users[1:]:
            CommentFactory(deck=deck, user=user)
        
        decks.append(deck)
    
    return {
        'organization': org,
        'users': users,
        'brand_kit': brand_kit,
        'template': template,
        'project': project,
        'decks': decks
    }


def create_usage_history(organization, days=30):
    """Create usage history for an organization"""
    usage_types = ['slides_created', 'exports_generated', 'storage_used', 'ai_requests']
    
    for day in range(days):
        date = datetime.utcnow() - timedelta(days=day)
        
        for usage_type in usage_types:
            # Create realistic usage patterns
            base_amounts = {
                'slides_created': 5,
                'exports_generated': 2,
                'storage_used': 1048576,  # 1MB
                'ai_requests': 10
            }
            
            amount = base_amounts[usage_type] * fake.random_int(1, 3)
            
            UsageRecordFactory(
                organization=organization,
                usage_type=usage_type,
                amount=amount,
                created_at=date
            )